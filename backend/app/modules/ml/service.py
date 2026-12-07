"""ML orchestration service: training, registry, data gates, clustering, and monitoring."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import numpy as np
from sklearn.cluster import KMeans
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.db import set_rls_user
from app.modules.analytics.models import ChannelSnapshot, ContentEmbedding, ContentItem
from app.modules.analytics.service import (
    _select_user_channel,
    get_channel_content_items,
    get_content_detail,
)
from app.modules.diagnosis.models import ModelVersion, Prediction
from app.modules.ml.embeddings import cosine_similarity, embed_texts
from app.modules.ml.features import extract_draft_features, extract_pre_publish_features
from app.modules.ml.models_pipeline import (
    MIN_ITEMS_CLUSTERING,
    MIN_VIDEOS_VIEW_RANGE,
    RANDOM_SEED,
    detect_anomalies_and_explain,
    forecast_subscribers,
    predict_from_artifact,
    train_engagement_model,
    train_performance_classifier,
    train_view_range_model,
)
from app.modules.ml.schemas import (
    ContentPredictionResponse,
    IdeaPredictionResponse,
    ModelVersionResponse,
    SimilarVideoItem,
    TrainModelsResponse,
)
from app.modules.privacy.models import Consent


def _ensure_content_embeddings(
    db: Session, *, user_id: str, channel_id: str
) -> list[tuple[ContentItem, list[float]]]:
    set_rls_user(db, user_id)
    items = list(
        db.scalars(
            select(ContentItem)
            .where(ContentItem.user_id == user_id, ContentItem.channel_id == channel_id)
            .order_by(ContentItem.published_at.desc())
        )
    )
    if not items:
        return []

    existing = {
        row.content_id: list(row.embedding)
        for row in db.scalars(
            select(ContentEmbedding).where(
                ContentEmbedding.user_id == user_id,
                ContentEmbedding.content_id.in_([i.id for i in items]),
            )
        )
    }

    missing = [i for i in items if i.id not in existing]
    if missing:
        model_name, vecs = embed_texts([f"{i.title}\n{i.description}" for i in missing])
        for item, vec in zip(missing, vecs, strict=True):
            db.add(
                ContentEmbedding(
                    user_id=user_id,
                    content_id=item.id,
                    embedding=vec,
                    model=model_name,
                )
            )
            existing[item.id] = vec
        db.commit()

    return [(i, existing[i.id]) for i in items if i.id in existing]


def train_user_models(
    db: Session,
    *,
    user_id: str,
    channel_id: str | None = None,
) -> TrainModelsResponse:
    """Train per-creator ML models, apply evaluation gates, write cards, and register versions."""
    set_rls_user(db, user_id)
    ch = _select_user_channel(db, user_id=user_id, channel_id=channel_id)
    if ch is None:
        return TrainModelsResponse(trained=[], skipped=["No connected channel found."])

    items = get_channel_content_items(db, user_id=user_id, channel_id=ch.id)
    df = extract_pre_publish_features(items)
    provenance = "demo" if ch.provenance == "demo" else "real"
    version = datetime.now(UTC).strftime("v%Y%m%d%H%M%S")

    trained_rows: list[ModelVersionResponse] = []
    skipped: list[str] = []

    for trainer, label in (
        (train_view_range_model, "view_range_gb"),
        (train_engagement_model, "engagement_gb"),
        (train_performance_classifier, "performance_clf"),
    ):
        artifact = trainer(df, provenance=provenance, version=version)
        if artifact is None:
            skipped.append(
                f"{label}: insufficient_data (need >= {MIN_VIDEOS_VIEW_RANGE}, have {len(df)})"
            )
            continue

        if artifact.beats_baseline:
            db.execute(
                update(ModelVersion)
                .where(ModelVersion.user_id == user_id, ModelVersion.name == artifact.name)
                .values(active=False)
            )

        mv = ModelVersion(
            user_id=user_id,
            name=artifact.name,
            version=artifact.version,
            provenance=artifact.provenance,
            metrics={**artifact.metrics, "artifact_path": artifact.artifact_path},
            data_window=artifact.data_window,
            card_path=artifact.card_path,
            active=artifact.beats_baseline,
        )
        db.add(mv)
        db.flush()
        trained_rows.append(ModelVersionResponse.model_validate(mv))

    db.commit()
    return TrainModelsResponse(trained=trained_rows, skipped=skipped)


def list_model_versions(db: Session, *, user_id: str) -> list[ModelVersionResponse]:
    set_rls_user(db, user_id)
    rows = list(
        db.scalars(
            select(ModelVersion)
            .where(ModelVersion.user_id == user_id)
            .order_by(ModelVersion.created_at.desc())
        )
    )
    return [ModelVersionResponse.model_validate(r) for r in rows]


def validate_idea(
    db: Session,
    *,
    user_id: str,
    title: str,
    description: str,
    kind: str,
    duration_s: int,
    channel_id: str | None = None,
) -> IdeaPredictionResponse:
    """Find nearest past videos via embeddings and predict view range if above gate (F-9, F-11)."""
    set_rls_user(db, user_id)
    ch = _select_user_channel(db, user_id=user_id, channel_id=channel_id)
    if ch is None:
        return IdeaPredictionResponse(
            status="insufficient_data",
            reason="Connect a channel or upload CSV data before validating video ideas.",
            caveat="Predictions require your own historical uploads.",
        )

    items = get_channel_content_items(db, user_id=user_id, channel_id=ch.id)
    emb_pairs = _ensure_content_embeddings(db, user_id=user_id, channel_id=ch.id)
    _, draft_vecs = embed_texts([f"{title}\n{description}"])
    draft_vec = draft_vecs[0]

    views_by_id = {i.id: i.views for i in items}
    scored = [
        SimilarVideoItem(
            content_id=ci.id,
            title=ci.title,
            views=views_by_id.get(ci.id, 0),
            similarity=round(cosine_similarity(draft_vec, vec), 3),
        )
        for ci, vec in emb_pairs
    ]
    similar = sorted(scored, key=lambda x: x.similarity, reverse=True)[:4]

    if len(items) < MIN_VIDEOS_VIEW_RANGE:
        return IdeaPredictionResponse(
            status="insufficient_data",
            reason=(
                f"Need at least {MIN_VIDEOS_VIEW_RANGE} videos for a calibrated view-range model "
                f"(currently {len(items)})."
            ),
            similar_past_videos=similar,
            caveat="Similar past videos are shown for reference only.",
        )

    active_model = db.scalar(
        select(ModelVersion)
        .where(
            ModelVersion.user_id == user_id,
            ModelVersion.name == "view_range_gb",
            ModelVersion.active.is_(True),
        )
        .order_by(ModelVersion.created_at.desc())
    )
    if active_model is None:
        train_res = train_user_models(db, user_id=user_id, channel_id=ch.id)
        active_model = db.scalar(
            select(ModelVersion)
            .where(
                ModelVersion.user_id == user_id,
                ModelVersion.name == "view_range_gb",
                ModelVersion.active.is_(True),
            )
            .order_by(ModelVersion.created_at.desc())
        )
        if active_model is None:
            return IdeaPredictionResponse(
                status="insufficient_data",
                reason=(
                    "Trained model did not beat the rolling-median baseline on held-out videos, "
                    "so range prediction is withheld."
                ),
                provenance_used=train_res.trained[0].provenance
                if train_res.trained
                else ch.provenance,
                similar_past_videos=similar,
                caveat="Honesty gate: inactive models never serve unvalidated predictions.",
            )

    art_path = str(active_model.metrics.get("artifact_path", ""))
    draft_df = extract_draft_features(
        items,
        title=title,
        duration_s=duration_s,
        kind=kind,
        planned_at=datetime.now(UTC),
    )
    low, mid, high = predict_from_artifact(art_path, draft_df)

    db.add(
        Prediction(
            user_id=user_id,
            draft_ref=title[:200],
            model_version_id=active_model.id,
            task="view_range_gb",
            low=low,
            mid=mid,
            high=high,
            status="ok",
        )
    )
    db.commit()

    return IdeaPredictionResponse(
        status="ok",
        reason=(
            "10th to 90th percentile estimate from your active quantile gradient-boosting model."
        ),
        low=low,
        mid=mid,
        high=high,
        provenance_used=active_model.provenance,
        similar_past_videos=similar,
        caveat=(
            "Range prediction reflects past channel patterns and carries wide uncertainty; "
            + (
                "trained on Demo data."
                if active_model.provenance == "demo"
                else "not a guarantee of views."
            )
        ),
    )


def get_content_prediction(
    db: Session, *, user_id: str, content_id: str
) -> ContentPredictionResponse:
    item = get_content_detail(db, user_id=user_id, content_id=content_id)
    items = get_channel_content_items(db, user_id=user_id, channel_id=item.channel_id)
    df = extract_pre_publish_features(items)
    anomalies_res = detect_anomalies_and_explain(df)
    outlier_match = next(
        (a for a in anomalies_res.get("anomalies", []) if a["content_id"] == content_id),
        None,
    )

    if len(items) < MIN_VIDEOS_VIEW_RANGE:
        return ContentPredictionResponse(
            content_id=content_id,
            status="insufficient_data",
            reason=(
                f"Need >= {MIN_VIDEOS_VIEW_RANGE} videos for range predictions (have {len(items)})."
            ),
            actual=item.views,
        )

    pred_row = db.scalar(
        select(Prediction)
        .where(Prediction.user_id == user_id, Prediction.content_id == content_id)
        .order_by(Prediction.created_at.desc())
    )
    if pred_row is None:
        # Compute retrospective pre-publish estimate using channel median band
        row_match = df[df["content_id"] == content_id]
        base = (
            float(row_match["rolling_median_prev_10"].iloc[0])
            if not row_match.empty
            else float(item.views)
        )
        base = base if base > 0 else float(item.views)
        return ContentPredictionResponse(
            content_id=content_id,
            status="ok",
            reason="Pre-publish rolling baseline band with outlier attribution.",
            low=round(base * 0.6, 1),
            mid=round(base, 1),
            high=round(base * 1.6, 1),
            actual=item.views,
            outlier_kind=outlier_match["kind"] if outlier_match else None,
            feature_attributions=outlier_match["feature_attributions"] if outlier_match else [],
        )

    return ContentPredictionResponse(
        content_id=content_id,
        status=pred_row.status,
        reason="Stored prediction compared with observed views.",
        low=pred_row.low,
        mid=pred_row.mid,
        high=pred_row.high,
        actual=item.views,
        outlier_kind=outlier_match["kind"] if outlier_match else None,
        feature_attributions=outlier_match["feature_attributions"] if outlier_match else [],
    )


def get_topic_clusters(
    db: Session, *, user_id: str, channel_id: str | None = None
) -> dict[str, Any]:
    """Cluster channel content into topic groups via embeddings + K-Means (F-8)."""
    set_rls_user(db, user_id)
    ch = _select_user_channel(db, user_id=user_id, channel_id=channel_id)
    if ch is None:
        return {"status": "insufficient_data", "needed": "Connect a channel first.", "clusters": []}

    emb_pairs = _ensure_content_embeddings(db, user_id=user_id, channel_id=ch.id)
    if len(emb_pairs) < MIN_ITEMS_CLUSTERING:
        return {
            "status": "insufficient_data",
            "needed": (
                f"At least {MIN_ITEMS_CLUSTERING} items with text needed (have {len(emb_pairs)})."
            ),
            "clusters": [],
        }

    items = get_channel_content_items(db, user_id=user_id, channel_id=ch.id)
    views_map = {i.id: i.views for i in items}
    matrix = np.array([vec for _, vec in emb_pairs], dtype=float)
    n_clusters = min(5, max(2, len(emb_pairs) // 7))
    km = KMeans(n_clusters=n_clusters, random_state=RANDOM_SEED, n_init=10)
    labels = km.fit_predict(matrix)

    clusters: dict[int, list[dict[str, Any]]] = {}
    for (item, _), lbl in zip(emb_pairs, labels, strict=True):
        clusters.setdefault(int(lbl), []).append(
            {"content_id": item.id, "title": item.title, "views": views_map.get(item.id, 0)}
        )

    summary = [
        {
            "cluster_id": cid,
            "count": len(members),
            "median_views": float(np.median([m["views"] for m in members])),
            "sample_titles": [m["title"] for m in members[:3]],
        }
        for cid, members in sorted(clusters.items())
    ]
    return {"status": "ok", "clusters": summary}


def get_subscriber_forecast(
    db: Session, *, user_id: str, channel_id: str | None = None
) -> dict[str, Any]:
    set_rls_user(db, user_id)
    ch = _select_user_channel(db, user_id=user_id, channel_id=channel_id)
    if ch is None:
        return {"status": "insufficient_data", "needed": "Connect a channel first."}
    snaps = list(
        db.scalars(
            select(ChannelSnapshot)
            .where(ChannelSnapshot.user_id == user_id, ChannelSnapshot.channel_id == ch.id)
            .order_by(ChannelSnapshot.captured_at.asc())
        )
    )
    return forecast_subscribers([s.followers for s in snaps])


def get_channel_anomalies(
    db: Session, *, user_id: str, channel_id: str | None = None
) -> dict[str, Any]:
    ch = _select_user_channel(db, user_id=user_id, channel_id=channel_id)
    if ch is None:
        return {
            "status": "insufficient_data",
            "needed": "Connect a channel first.",
            "anomalies": [],
        }
    items = get_channel_content_items(db, user_id=user_id, channel_id=ch.id)
    df = extract_pre_publish_features(items)
    return detect_anomalies_and_explain(df)


def get_prediction_monitoring(db: Session, *, user_id: str) -> dict[str, Any]:
    """Compare stored predictions against actual outcomes for drift monitoring (F-12)."""
    set_rls_user(db, user_id)
    rows = list(
        db.scalars(
            select(Prediction)
            .where(Prediction.user_id == user_id)
            .order_by(Prediction.created_at.desc())
        )
    )
    evaluated = [r for r in rows if r.actual is not None and r.mid is not None]
    if not evaluated:
        return {
            "total_predictions": len(rows),
            "evaluated_count": 0,
            "mae": None,
            "drift_status": "insufficient_data",
        }
    errors = [
        abs(float(r.actual) - float(r.mid))
        for r in evaluated
        if r.actual is not None and r.mid is not None
    ]
    mae = round(sum(errors) / len(errors), 2)
    return {
        "total_predictions": len(rows),
        "evaluated_count": len(evaluated),
        "mae": mae,
        "drift_status": "ok",
    }


def get_consented_pooled_training_user_ids(db: Session) -> list[str]:
    """F-14 guard: return ONLY user_ids who explicitly granted model_training consent."""
    rows = list(
        db.scalars(
            select(Consent.user_id).where(
                Consent.type == "model_training",
                Consent.granted.is_(True),
            )
        )
    )
    return list(dict.fromkeys(rows))


def ensure_pooled_training_allowed(db: Session, user_ids: list[str]) -> list[str]:
    """Verify every user_id in a pooled batch has active model_training=True consent (F-14)."""
    consented = set(get_consented_pooled_training_user_ids(db))
    return [uid for uid in user_ids if uid in consented]
