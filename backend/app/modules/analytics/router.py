"""HTTP router for /analytics/* endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.modules.analytics import service
from app.modules.analytics.schemas import (
    AnalyticsOverviewResponse,
    ComparePeriodsResponse,
    ContentMetricsItem,
    RetentionDetailResponse,
    TimeseriesResponse,
)
from app.modules.auth.deps import get_current_user
from app.modules.auth.models import User

analytics_router = APIRouter(prefix="/analytics", tags=["analytics"])


@analytics_router.get("/overview", response_model=AnalyticsOverviewResponse)
def analytics_overview(
    channel_id: str | None = Query(default=None),
    platform: str | None = Query(default=None),
    days: int = Query(default=28, ge=7, le=365),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalyticsOverviewResponse:
    return service.get_analytics_overview(
        db,
        user_id=user.id,
        channel_id=channel_id,
        platform=platform,
        days=days,
    )


@analytics_router.get("/timeseries", response_model=TimeseriesResponse)
def analytics_timeseries(
    channel_id: str | None = Query(default=None),
    platform: str | None = Query(default=None),
    granularity: str = Query(default="daily", pattern="^(daily|weekly|monthly)$"),
    days: int = Query(default=56, ge=7, le=365),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TimeseriesResponse:
    return service.get_analytics_timeseries(
        db,
        user_id=user.id,
        channel_id=channel_id,
        platform=platform,
        granularity=granularity,
        days=days,
    )


@analytics_router.get("/compare", response_model=ComparePeriodsResponse)
def analytics_compare(
    channel_id: str | None = Query(default=None),
    days: int = Query(default=28, ge=7, le=180),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ComparePeriodsResponse:
    return service.compare_periods(db, user_id=user.id, channel_id=channel_id, days=days)


@analytics_router.get("/content", response_model=list[ContentMetricsItem])
def analytics_content(
    channel_id: str | None = Query(default=None),
    platform: str | None = Query(default=None),
    kind_group: str | None = Query(default=None, pattern="^(shorts|long_form)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ContentMetricsItem]:
    return service.get_channel_content_items(
        db,
        user_id=user.id,
        channel_id=channel_id,
        platform=platform,
        kind_group=kind_group,
    )


@analytics_router.get("/content/{content_id}", response_model=ContentMetricsItem)
def analytics_content_detail(
    content_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContentMetricsItem:
    return service.get_content_detail(db, user_id=user.id, content_id=content_id)


@analytics_router.get("/retention/{content_id}", response_model=RetentionDetailResponse)
def analytics_content_retention(
    content_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RetentionDetailResponse:
    return service.get_content_retention(db, user_id=user.id, content_id=content_id)
