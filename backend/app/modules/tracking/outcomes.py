"""Recommendation outcome measurement with control comparison and causal caveat (H-3)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from statistics import median
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import set_rls_user
from app.core.errors import NotFoundError
from app.modules.analytics.service import get_channel_content_items
from app.modules.tracking.models import Recommendation, RecommendationOutcome


def measure_recommendation_outcome(
    db: Session,
    *,
    user_id: str,
    recommendation_id: str,
    window_days: int = 14,
    force_window_complete: bool = False,
) -> dict[str, Any]:
    """Compare treated-window content vs baseline + prior trend control with causal caveat."""
    set_rls_user(db, user_id)
    rec = db.scalar(
        select(Recommendation).where(
            Recommendation.id == recommendation_id,
            Recommendation.user_id == user_id,
        )
    )
    if rec is None:
        raise NotFoundError("Recommendation not found.")

    now = datetime.now(UTC)
    ref_start = rec.done_at or rec.accepted_at
    if ref_start is None:
        return {
            "status": "not_ready",
            "message": "Accept and complete the recommendation before measuring outcomes.",
        }

    ref_utc = ref_start if ref_start.tzinfo else ref_start.replace(tzinfo=UTC)
    if not force_window_complete and (now - ref_utc) < timedelta(days=window_days):
        return {
            "status": "measuring",
            "message": (
                f"Measurement window ({window_days} days) has not ended yet. "
                "Observed change will be computed once the window finishes."
            ),
        }

    items = get_channel_content_items(db, user_id=user_id, channel_id=rec.channel_id)
    after_items = [i for i in items if i.published_at >= ref_utc]
    control_items = [i for i in items if i.published_at < ref_utc]

    if len(after_items) < 2 or len(control_items) < 2:
        return {
            "status": "insufficient_data",
            "message": (
                "Too little data to measure reliably (need at least 2 uploads before and "
                "2 uploads after the change)."
            ),
        }

    after_med_views = float(median([i.views for i in after_items]))
    # control_items is sorted newest-first, so slice [:6] for the 6 most recent prior uploads
    recent_ctrl = control_items[:6]
    ctrl_med_views = float(median([i.views for i in recent_ctrl]))
    after_med_eng = float(median([i.engagement_rate for i in after_items]))
    ctrl_med_eng = float(median([i.engagement_rate for i in recent_ctrl]))

    views_delta_pct = (
        round(((after_med_views - ctrl_med_views) / ctrl_med_views) * 100.0, 1)
        if ctrl_med_views > 0
        else 0.0
    )
    eng_delta_pct = (
        round(((after_med_eng - ctrl_med_eng) / ctrl_med_eng) * 100.0, 1)
        if ctrl_med_eng > 0
        else 0.0
    )

    after_payload = {
        "median_views": round(after_med_views, 1),
        "median_engagement_rate": round(after_med_eng, 4),
        "sample_size": len(after_items),
    }
    delta_payload = {
        "observed_views_change_pct": views_delta_pct,
        "observed_engagement_change_pct": eng_delta_pct,
        "control_median_views": round(ctrl_med_views, 1),
        "label": "Observed change",
    }
    caveat = (
        "Observed change compared against your prior uploads as a baseline control. "
        "This may have contributed to the shift, but does not prove cause (topic, timing, "
        "and platform distribution also vary)."
    )

    outcome = db.scalar(
        select(RecommendationOutcome).where(
            RecommendationOutcome.recommendation_id == rec.id,
            RecommendationOutcome.user_id == user_id,
        )
    )
    if outcome is None:
        outcome = RecommendationOutcome(
            user_id=user_id,
            recommendation_id=rec.id,
            window_days=window_days,
            after=after_payload,
            delta=delta_payload,
            method="before_after_with_control_median",
            caveat=caveat,
            measured_at=now,
        )
        db.add(outcome)
    else:
        outcome.window_days = window_days
        outcome.after = after_payload
        outcome.delta = delta_payload
        outcome.caveat = caveat
        outcome.measured_at = now
    rec.status = "result"
    db.commit()
    db.refresh(outcome)
    return {
        "status": "result",
        "recommendation_id": rec.id,
        "window_days": window_days,
        "after": after_payload,
        "delta": delta_payload,
        "caveat": caveat,
    }
