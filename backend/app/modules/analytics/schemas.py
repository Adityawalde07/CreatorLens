"""Pydantic schemas for deterministic analytics endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class ChannelOverviewInfo(BaseModel):
    id: str
    platform: str
    handle: str
    title: str
    provenance: str
    followers: int
    total_views: int
    last_synced_at: datetime | None = None


class PeriodMetrics(BaseModel):
    views: int
    likes: int
    comments: int
    shares: int
    saves: int
    engagement_rate: float
    avg_ctr: float | None
    avg_view_duration_s: float | None
    uploads_count: int


class SplitSummary(BaseModel):
    kind_group: str
    count: int
    median_views: float
    avg_engagement_rate: float


class AnalyticsOverviewResponse(BaseModel):
    channel: ChannelOverviewInfo | None
    is_demo: bool
    provenance: str
    period_days: int
    current: PeriodMetrics
    previous: PeriodMetrics
    views_change_pct: float | None
    trend: str
    platform_note: str
    format_split: list[SplitSummary]
    top_content: list[dict[str, Any]]
    worst_content: list[dict[str, Any]]


class TimeseriesPoint(BaseModel):
    date: str
    views: int
    followers: int
    likes: int


class TimeseriesResponse(BaseModel):
    channel_id: str | None
    platform: str | None
    is_demo: bool
    granularity: str
    points: list[TimeseriesPoint]


class ComparePeriodsResponse(BaseModel):
    channel_id: str | None
    current_days: int
    current: PeriodMetrics
    previous: PeriodMetrics
    views_delta_pct: float | None
    engagement_delta_pct: float | None
    caveat: str


class ContentMetricsItem(BaseModel):
    id: str
    channel_id: str
    platform: str
    kind: str
    title: str
    published_at: datetime
    duration_s: int
    views: int
    likes: int
    comments: int
    shares: int
    saves: int
    ctr: float | None
    avg_view_duration: float | None
    engagement_rate: float
    provenance: str


class RetentionDetailResponse(BaseModel):
    content_id: str
    title: str
    available: bool
    reason: str
    bins: list[float]
    drop_off_pct: int | None
    early_hook_retention: float | None
