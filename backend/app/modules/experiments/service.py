"""Experiment Lab service with control-group comparison and uncertainty caveats (H-6)."""

from __future__ import annotations

from datetime import UTC, datetime
from statistics import median
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import set_rls_user
from app.core.errors import NotFoundError
from app.modules.analytics.service import _select_user_channel, get_channel_content_items
from app.modules.tracking.models import Experiment


class ExperimentCreateRequest(BaseModel):
    hypothesis: str = Field(min_length=5, max_length=500)
    change: str = Field(min_length=3, max_length=500)
    channel_id: str | None = None
    control_set: list[str] | None = None


class ExperimentCloseRequest(BaseModel):
    notes: str = Field(default="", max_length=500)
    treated_views_override: float | None = None


class ExperimentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    channel_id: str | None
    hypothesis: str
    change: str
    start_at: datetime
    end_at: datetime | None
    control_set: list[str] | None
    before: dict[str, Any] | None
    after: dict[str, Any] | None
    result: dict[str, Any] | None
    caveat: str | None
    status: str
    created_at: datetime


def create_experiment(
    db: Session, *, user_id: str, payload: ExperimentCreateRequest
) -> ExperimentResponse:
    set_rls_user(db, user_id)
    ch = _select_user_channel(db, user_id=user_id, channel_id=payload.channel_id)
    items = get_channel_content_items(db, user_id=user_id, channel_id=ch.id if ch else None)

    control_ids = payload.control_set or [i.id for i in items[:6]]
    before_med_views = float(median([i.views for i in items[:8]])) if items else 0.0
    before_med_eng = float(median([i.engagement_rate for i in items[:8]])) if items else 0.0

    exp = Experiment(
        user_id=user_id,
        channel_id=ch.id if ch else None,
        hypothesis=payload.hypothesis,
        change=payload.change,
        start_at=datetime.now(UTC),
        control_set=control_ids,
        before={
            "median_views": round(before_med_views, 1),
            "median_engagement_rate": round(before_med_eng, 4),
            "sample_size": min(8, len(items)),
        },
        caveat=(
            "Control group uses your untouched historical videos. Use YouTube Studio's native "
            "Test & Compare tool for randomized thumbnail A/B testing."
        ),
        status="active",
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return ExperimentResponse.model_validate(exp)


def list_experiments(db: Session, *, user_id: str) -> list[ExperimentResponse]:
    set_rls_user(db, user_id)
    rows = list(
        db.scalars(
            select(Experiment)
            .where(Experiment.user_id == user_id)
            .order_by(Experiment.created_at.desc())
        )
    )
    return [ExperimentResponse.model_validate(r) for r in rows]


def get_experiment(db: Session, *, user_id: str, experiment_id: str) -> ExperimentResponse:
    set_rls_user(db, user_id)
    exp = db.scalar(
        select(Experiment).where(Experiment.id == experiment_id, Experiment.user_id == user_id)
    )
    if exp is None:
        raise NotFoundError("Experiment not found.")
    return ExperimentResponse.model_validate(exp)


def close_experiment(
    db: Session,
    *,
    user_id: str,
    experiment_id: str,
    payload: ExperimentCloseRequest,
) -> ExperimentResponse:
    set_rls_user(db, user_id)
    exp = db.scalar(
        select(Experiment).where(Experiment.id == experiment_id, Experiment.user_id == user_id)
    )
    if exp is None:
        raise NotFoundError("Experiment not found.")

    now = datetime.now(UTC)
    items = get_channel_content_items(db, user_id=user_id, channel_id=exp.channel_id)
    start_utc = exp.start_at if exp.start_at.tzinfo else exp.start_at.replace(tzinfo=UTC)
    treated = [i for i in items if i.published_at >= start_utc]

    before_views = float((exp.before or {}).get("median_views", 0.0))
    if payload.treated_views_override is not None:
        after_views = float(payload.treated_views_override)
        n_treated = max(1, len(treated))
    elif treated:
        after_views = float(median([i.views for i in treated]))
        n_treated = len(treated)
    else:
        after_views = before_views
        n_treated = 0

    delta_pct = (
        round(((after_views - before_views) / before_views) * 100.0, 1) if before_views > 0 else 0.0
    )
    uncertainty = "high" if n_treated < 3 else "medium"
    exp.end_at = now
    exp.after = {"median_views": round(after_views, 1), "sample_size": n_treated}
    exp.result = {
        "label": "Observed change",
        "observed_views_change_pct": delta_pct,
        "uncertainty": uncertainty,
        "notes": payload.notes,
        "status": "too_little_data" if n_treated == 0 else "measured",
    }
    exp.caveat = (
        f"Observed change ({delta_pct:+.1f}%, {uncertainty} uncertainty, n={n_treated} treated). "
        "May have contributed to results, not proof of causation."
    )
    exp.status = "closed"
    db.commit()
    db.refresh(exp)
    return ExperimentResponse.model_validate(exp)
