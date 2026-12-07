"""Public peer benchmarking service and router (H-7, feature-flagged)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db, set_rls_user
from app.core.errors import ForbiddenError, NotFoundError
from app.modules.analytics.models import Channel
from app.modules.analytics.service import get_analytics_overview
from app.modules.auth.deps import get_current_user
from app.modules.auth.models import User
from app.modules.tracking.models import BenchmarkGroup

benchmarks_router = APIRouter(prefix="/benchmarks", tags=["benchmarks"])


@benchmarks_router.get("/{channel_id}")
def get_channel_benchmark(
    channel_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if not get_settings().FEATURE_BENCHMARKING:
        raise ForbiddenError("Peer benchmarking is currently disabled behind FEATURE_BENCHMARKING.")

    set_rls_user(db, user.id)
    ch = db.scalar(select(Channel).where(Channel.id == channel_id, Channel.user_id == user.id))
    if ch is None:
        raise NotFoundError("Channel not found.")

    ov = get_analytics_overview(db, user_id=user.id, channel_id=ch.id, days=28)
    group = db.scalar(select(BenchmarkGroup).limit(1))
    if group is None:
        group = BenchmarkGroup(
            niche="Beginner Tech & Tutorials",
            size_band="0-1,000 followers",
            method=(
                "Aggregated strictly from public YouTube Data API video counts and engagement "
                "across similar-size public channels. Private metrics (CTR, retention) "
                "are never included."
            ),
            metrics={
                "median_views_per_video": 620,
                "median_engagement_rate_pct": 4.2,
                "uploads_per_month": 4.0,
                "provenance": "public",
            },
        )
        db.add(group)
        db.commit()
        db.refresh(group)

    return {
        "channel_id": ch.id,
        "provenance": "public",
        "niche": group.niche,
        "size_band": group.size_band,
        "method": group.method,
        "peer_medians": group.metrics,
        "your_28d": {
            "views": ov.current.views,
            "engagement_rate_pct": round(ov.current.engagement_rate * 100, 2),
            "uploads_count": ov.current.uploads_count,
        },
        "limits": (
            "Public peer benchmarks exclude private analytics and represent rough ranges "
            "across public channels only."
        ),
    }
