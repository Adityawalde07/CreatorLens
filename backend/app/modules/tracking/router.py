"""Recommendation lifecycle router (GET /recommendations, PATCH /recommendations/{id})."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db, set_rls_user
from app.core.errors import NotFoundError
from app.modules.analytics.service import get_analytics_overview
from app.modules.auth.deps import get_current_user
from app.modules.auth.models import User
from app.modules.tracking.models import Recommendation, RecommendationOutcome
from app.modules.tracking.outcomes import measure_recommendation_outcome

tracking_router = APIRouter(prefix="/recommendations", tags=["recommendations"])


class RecommendationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    finding_id: str | None
    channel_id: str | None
    kind: str
    text: str
    why: str
    status: str
    baseline: dict[str, Any] | None
    accepted_at: datetime | None
    done_at: datetime | None
    created_at: datetime


class RecommendationStatusPatch(BaseModel):
    status: str = Field(pattern="^(new|accepted|done|measuring|result)$")


@tracking_router.get("", response_model=list[RecommendationResponse])
def list_recommendations(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[RecommendationResponse]:
    set_rls_user(db, user.id)
    rows = list(
        db.scalars(
            select(Recommendation)
            .where(Recommendation.user_id == user.id)
            .order_by(Recommendation.created_at.desc())
        )
    )
    return [RecommendationResponse.model_validate(r) for r in rows]


@tracking_router.patch("/{rec_id}", response_model=RecommendationResponse)
def update_recommendation_status(
    rec_id: str,
    payload: RecommendationStatusPatch,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecommendationResponse:
    set_rls_user(db, user.id)
    row = db.scalar(
        select(Recommendation).where(Recommendation.id == rec_id, Recommendation.user_id == user.id)
    )
    if row is None:
        raise NotFoundError("Recommendation not found.")

    now = datetime.now(UTC)
    row.status = payload.status
    if payload.status == "accepted" and row.baseline is None:
        ov = get_analytics_overview(db, user_id=user.id, channel_id=row.channel_id, days=14)
        row.accepted_at = now
        row.baseline = {
            "captured_at": now.isoformat(),
            "period_days": 14,
            "views": ov.current.views,
            "engagement_rate": ov.current.engagement_rate,
            "avg_ctr": ov.current.avg_ctr,
            "avg_view_duration_s": ov.current.avg_view_duration_s,
            "uploads_count": ov.current.uploads_count,
        }
    elif payload.status == "done":
        row.done_at = now
        if row.baseline is None:
            ov = get_analytics_overview(db, user_id=user.id, channel_id=row.channel_id, days=14)
            row.baseline = {
                "captured_at": now.isoformat(),
                "period_days": 14,
                "views": ov.current.views,
                "engagement_rate": ov.current.engagement_rate,
                "avg_ctr": ov.current.avg_ctr,
                "avg_view_duration_s": ov.current.avg_view_duration_s,
                "uploads_count": ov.current.uploads_count,
            }
        row.status = "measuring"
    db.commit()
    db.refresh(row)
    return RecommendationResponse.model_validate(row)


@tracking_router.get("/{rec_id}/outcome")
def get_recommendation_outcome(
    rec_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    set_rls_user(db, user.id)
    rec = db.scalar(
        select(Recommendation).where(Recommendation.id == rec_id, Recommendation.user_id == user.id)
    )
    if rec is None:
        raise NotFoundError("Recommendation not found.")

    outcome = db.scalar(
        select(RecommendationOutcome)
        .where(
            RecommendationOutcome.recommendation_id == rec.id,
            RecommendationOutcome.user_id == user.id,
        )
        .order_by(RecommendationOutcome.measured_at.desc())
    )
    if outcome is None:
        return {
            "recommendation_id": rec.id,
            "status": rec.status,
            "baseline": rec.baseline,
            "outcome": None,
            "message": (
                "Measurement window is still in progress or recommendation "
                "has not been marked done."
            ),
        }
    return {
        "recommendation_id": rec.id,
        "status": rec.status,
        "baseline": rec.baseline,
        "outcome": {
            "window_days": outcome.window_days,
            "after": outcome.after,
            "delta": outcome.delta,
            "method": outcome.method,
            "caveat": outcome.caveat,
            "measured_at": outcome.measured_at,
        },
    }


@tracking_router.post("/{rec_id}/measure")
def trigger_measure_outcome(
    rec_id: str,
    window_days: int = Query(default=14, ge=1, le=90),
    force_window_complete: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return measure_recommendation_outcome(
        db,
        user_id=user.id,
        recommendation_id=rec_id,
        window_days=window_days,
        force_window_complete=force_window_complete,
    )
