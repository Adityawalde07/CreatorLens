"""Tests for ML features, leakage, chronological splits, gates, model cards, and consent guard."""

from __future__ import annotations

import pathlib
from datetime import UTC, datetime, timedelta

import numpy as np
from app.core.config import get_settings
from app.modules.analytics.schemas import ContentMetricsItem
from app.modules.auth.schemas import ConsentItem, ConsentsUpdateRequest
from app.modules.auth.service import register_user, update_consents
from app.modules.ingestion.csv_importer import import_csv_analytics
from app.modules.ml.embeddings import cosine_similarity, embed_texts
from app.modules.ml.features import extract_pre_publish_features
from app.modules.ml.models_pipeline import forecast_subscribers
from app.modules.ml.service import (
    ensure_pooled_training_allowed,
    get_consented_pooled_training_user_ids,
)
from app.modules.ml.splitting import chronological_split
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from tests.conftest import register_and_verify


def _sample_items(n: int = 32) -> list[ContentMetricsItem]:
    now = datetime.now(UTC)
    items: list[ContentMetricsItem] = []
    for i in range(n):
        views = 500 + (i * 40) + (900 if i % 5 == 0 else 0)
        items.append(
            ContentMetricsItem(
                id=f"vid-{i}",
                channel_id="ch-ml",
                platform="youtube",
                kind="video",
                title=f"Camera Tip #{i}" if i % 2 == 0 else f"How to Edit Video {i}?",
                published_at=now - timedelta(days=(n - i) * 3),
                duration_s=420 + (i % 4) * 60,
                views=views,
                likes=int(views * 0.05),
                comments=int(views * 0.01),
                shares=4,
                saves=0,
                ctr=0.05,
                avg_view_duration=210.0,
                engagement_rate=0.06,
                provenance="api",
            )
        )
    return items


def test_chronological_split_and_zero_feature_leakage() -> None:
    items = _sample_items(32)
    df1 = extract_pre_publish_features(items)

    # Mutate the newest 5 videos to extreme view counts; earlier rows MUST remain identical
    mutated = _sample_items(32)
    for k in range(27, 32):
        mutated[k].views = 9_999_999
    df2 = extract_pre_publish_features(mutated)

    pd_cols = ["rolling_median_prev_5", "rolling_median_prev_10", "recent_trend_ratio"]
    assert np.allclose(df1.iloc[:27][pd_cols].to_numpy(), df2.iloc[:27][pd_cols].to_numpy())

    split = chronological_split(df1)
    assert split.train["published_at"].max() < split.val["published_at"].min()
    assert split.val["published_at"].max() < split.test["published_at"].min()


def test_data_gates_return_insufficient_data_for_small_channel(
    client: TestClient, db_session: Session
) -> None:
    auth = register_and_verify(client, email="small_ml@example.com")
    headers = {"Authorization": auth["Authorization"]}

    # Upload 6 rows via CSV (below all ML gates)
    rows = ["title,published_at,views,likes,comments"]
    for i in range(6):
        rows.append(f"Small Video {i},2026-10-0{i + 1},{200 + i * 20},10,2")
    csv_bytes = "\n".join(rows).encode("utf-8")
    up = client.post(
        "/api/v1/uploads/csv",
        data={"platform": "youtube"},
        files={"file": ("small.csv", csv_bytes, "text/csv")},
        headers=headers,
    )
    assert up.status_code == 200

    idea = client.post(
        "/api/v1/predictions/idea",
        json={"title": "Next beginner mic test", "duration_s": 400},
        headers=headers,
    )
    assert idea.status_code == 200
    assert idea.json()["status"] == "insufficient_data"

    clusters = client.get("/api/v1/ml/clusters", headers=headers)
    assert clusters.status_code == 200
    assert clusters.json()["status"] == "insufficient_data"

    anom = client.get("/api/v1/ml/anomalies", headers=headers)
    assert anom.status_code == 200
    assert anom.json()["status"] == "insufficient_data"

    sub_fc = client.get("/api/v1/ml/forecast/subscribers", headers=headers)
    assert sub_fc.status_code == 200
    assert sub_fc.json()["status"] == "insufficient_data"


def test_ml_training_model_cards_predictions_and_tenant_isolation(
    client: TestClient,
    tmp_path: pathlib.Path,
    monkeypatch: object,
) -> None:
    monkeypatch.setenv("MODEL_REGISTRY_PATH", str(tmp_path / "artifacts"))  # type: ignore[attr-defined]
    get_settings.cache_clear()

    user_a = register_and_verify(client, email="ml_a@example.com")
    client.cookies.clear()
    user_b = register_and_verify(client, email="ml_b@example.com")
    client.cookies.clear()

    ha = {"Authorization": user_a["Authorization"]}
    hb = {"Authorization": user_b["Authorization"]}

    conn = client.get("/api/v1/integrations/youtube/connect", headers=ha)
    cb = client.get(
        "/api/v1/integrations/youtube/callback",
        params={"code": "mock_code", "state": conn.json()["state"]},
        headers=ha,
    )
    assert cb.status_code == 200

    tr = client.post("/api/v1/ml/train", headers=ha)
    assert tr.status_code == 200
    trained = tr.json()["trained"]
    assert len(trained) >= 2
    for mv in trained:
        assert mv["provenance"] == "demo"
        assert mv["card_path"]
        assert "beats_baseline" in mv["metrics"]

    idea = client.post(
        "/api/v1/predictions/idea",
        json={"title": "Camera settings for beginners in Hindi", "duration_s": 500},
        headers=ha,
    )
    assert idea.status_code == 200
    assert len(idea.json()["similar_past_videos"]) > 0

    sub_fc = client.get("/api/v1/ml/forecast/subscribers", headers=ha)
    assert sub_fc.status_code == 200
    assert sub_fc.json()["status"] == "ok"
    assert sub_fc.json()["low"] <= sub_fc.json()["mid"] <= sub_fc.json()["high"]

    clusters = client.get("/api/v1/ml/clusters", headers=ha)
    assert clusters.status_code == 200
    assert clusters.json()["status"] == "ok"
    assert len(clusters.json()["clusters"]) >= 2

    # Tenant isolation: User B cannot access User A's content prediction
    item_id = idea.json()["similar_past_videos"][0]["content_id"]
    assert client.get(f"/api/v1/predictions/content/{item_id}", headers=ha).status_code == 200
    assert client.get(f"/api/v1/predictions/content/{item_id}", headers=hb).status_code == 404

    get_settings.cache_clear()


def test_multilingual_stub_embeddings_and_pooled_consent_guard(db_session: Session) -> None:
    _, vecs = embed_texts(
        [
            "माइक और लाइटिंग सेटअप हिंदी में",
            "माइक आणि लाइटिंग टिप्स मराठी",
            "Camera lighting setup guide",
        ]
    )
    assert len(vecs) == 3
    assert len(vecs[0]) == 384
    assert cosine_similarity(vecs[0], vecs[0]) > 0.99

    # Subscriber forecast helper sanity
    fc = forecast_subscribers([100 + i * 3 for i in range(65)], horizon_days=14)
    assert fc["status"] == "ok"
    assert fc["mid"] >= 290

    # F-14 consent guard
    u_no = register_user(
        db_session,
        email="noconsent@example.com",
        password="StrongPassword999",
        display_name="No",
    )
    u_yes = register_user(
        db_session,
        email="yesconsent@example.com",
        password="StrongPassword999",
        display_name="Yes",
    )
    update_consents(
        db_session,
        user_id=u_yes.id,
        payload=ConsentsUpdateRequest(consents=[ConsentItem(type="model_training", granted=True)]),
    )
    consented = get_consented_pooled_training_user_ids(db_session)
    assert u_yes.id in consented
    assert u_no.id not in consented
    assert ensure_pooled_training_allowed(db_session, [u_no.id, u_yes.id]) == [u_yes.id]
    # Unused import guard check
    assert callable(import_csv_analytics)
