"""Deterministic creator analytics service (Facts layer, E-1, E-2, E-7)."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime, timedelta
from statistics import median

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import set_rls_user
from app.core.errors import NotFoundError
from app.modules.analytics.models import (
    Channel,
    ChannelSnapshot,
    ContentItem,
    ContentSnapshot,
    RetentionCurve,
)
from app.modules.analytics.schemas import (
    AnalyticsOverviewResponse,
    ChannelOverviewInfo,
    ComparePeriodsResponse,
    ContentMetricsItem,
    PeriodMetrics,
    RetentionDetailResponse,
    SplitSummary,
    TimeseriesPoint,
    TimeseriesResponse,
)
from app.modules.integrations.models import ConnectedAccount


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def _select_user_channel(
    db: Session,
    *,
    user_id: str,
    channel_id: str | None = None,
    platform: str | None = None,
) -> Channel | None:
    set_rls_user(db, user_id)
    if channel_id:
        ch = db.scalar(select(Channel).where(Channel.id == channel_id, Channel.user_id == user_id))
        if ch is None:
            raise NotFoundError("Channel not found.")
        return ch

    stmt = select(Channel).where(Channel.user_id == user_id)
    if platform:
        stmt = stmt.where(Channel.platform == platform.lower().strip())
    stmt = stmt.order_by(Channel.created_at.desc())
    return db.scalar(stmt)


def _latest_snapshots_map(
    db: Session, *, user_id: str, content_ids: list[str]
) -> dict[str, ContentSnapshot]:
    if not content_ids:
        return {}
    ranked = (
        select(
            ContentSnapshot.id.label("snap_id"),
            func.row_number()
            .over(
                partition_by=ContentSnapshot.content_id,
                order_by=ContentSnapshot.captured_at.desc(),
            )
            .label("rn"),
        )
        .where(
            ContentSnapshot.user_id == user_id,
            ContentSnapshot.content_id.in_(content_ids),
        )
        .subquery()
    )
    rows = db.scalars(
        select(ContentSnapshot)
        .join(ranked, ContentSnapshot.id == ranked.c.snap_id)
        .where(ranked.c.rn == 1)
    )
    return {row.content_id: row for row in rows}


def get_channel_content_items(
    db: Session,
    *,
    user_id: str,
    channel_id: str | None = None,
    platform: str | None = None,
    kind_group: str | None = None,
) -> list[ContentMetricsItem]:
    ch = _select_user_channel(db, user_id=user_id, channel_id=channel_id, platform=platform)
    if ch is None:
        return []

    items = list(
        db.scalars(
            select(ContentItem)
            .where(ContentItem.user_id == user_id, ContentItem.channel_id == ch.id)
            .order_by(ContentItem.published_at.desc())
        )
    )
    snap_map = _latest_snapshots_map(db, user_id=user_id, content_ids=[i.id for i in items])

    out: list[ContentMetricsItem] = []
    for item in items:
        is_short = item.kind in ("short", "reel") or (0 < item.duration_s <= 60)
        if kind_group == "shorts" and not is_short:
            continue
        if kind_group == "long_form" and is_short:
            continue

        snap = snap_map.get(item.id)
        views = snap.views if snap else 0
        likes = snap.likes if snap else 0
        comments = snap.comments if snap else 0
        shares = snap.shares if snap else 0
        saves = snap.saves if snap else 0
        eng_rate = round((likes + comments) / views, 4) if views > 0 else 0.0
        out.append(
            ContentMetricsItem(
                id=item.id,
                channel_id=item.channel_id,
                platform=item.platform,
                kind=item.kind,
                title=item.title,
                published_at=_as_utc(item.published_at),
                duration_s=item.duration_s,
                views=views,
                likes=likes,
                comments=comments,
                shares=shares,
                saves=saves,
                ctr=snap.ctr if snap else None,
                avg_view_duration=snap.avg_view_duration if snap else None,
                engagement_rate=eng_rate,
                provenance=item.provenance,
            )
        )
    return out


def _aggregate_period(items: list[ContentMetricsItem]) -> PeriodMetrics:
    if not items:
        return PeriodMetrics(
            views=0,
            likes=0,
            comments=0,
            shares=0,
            saves=0,
            engagement_rate=0.0,
            avg_ctr=None,
            avg_view_duration_s=None,
            uploads_count=0,
        )
    views = sum(i.views for i in items)
    likes = sum(i.likes for i in items)
    comments = sum(i.comments for i in items)
    shares = sum(i.shares for i in items)
    saves = sum(i.saves for i in items)
    eng = round((likes + comments) / views, 4) if views > 0 else 0.0
    ctrs = [i.ctr for i in items if i.ctr is not None]
    avds = [i.avg_view_duration for i in items if i.avg_view_duration is not None]
    return PeriodMetrics(
        views=views,
        likes=likes,
        comments=comments,
        shares=shares,
        saves=saves,
        engagement_rate=eng,
        avg_ctr=round(sum(ctrs) / len(ctrs), 4) if ctrs else None,
        avg_view_duration_s=round(sum(avds) / len(avds), 1) if avds else None,
        uploads_count=len(items),
    )


def get_analytics_overview(
    db: Session,
    *,
    user_id: str,
    channel_id: str | None = None,
    platform: str | None = None,
    days: int = 28,
) -> AnalyticsOverviewResponse:
    ch = _select_user_channel(db, user_id=user_id, channel_id=channel_id, platform=platform)
    if ch is None:
        empty = _aggregate_period([])
        return AnalyticsOverviewResponse(
            channel=None,
            is_demo=False,
            provenance="none",
            period_days=days,
            current=empty,
            previous=empty,
            views_change_pct=None,
            trend="insufficient_data",
            platform_note="Connect a channel or upload a CSV to view analytics.",
            format_split=[],
            top_content=[],
            worst_content=[],
        )

    acct = db.scalar(
        select(ConnectedAccount).where(
            ConnectedAccount.id == ch.account_id,
            ConnectedAccount.user_id == user_id,
        )
    )
    latest_ch_snap = db.scalar(
        select(ChannelSnapshot)
        .where(ChannelSnapshot.channel_id == ch.id, ChannelSnapshot.user_id == user_id)
        .order_by(ChannelSnapshot.captured_at.desc())
    )

    items = get_channel_content_items(db, user_id=user_id, channel_id=ch.id)
    now = datetime.now(UTC)
    cur_start = now - timedelta(days=days)
    prev_start = now - timedelta(days=days * 2)

    cur_items = [i for i in items if i.published_at >= cur_start]
    prev_items = [i for i in items if prev_start <= i.published_at < cur_start]

    cur_metrics = _aggregate_period(cur_items)
    prev_metrics = _aggregate_period(prev_items)

    views_change_pct: float | None = None
    trend = "steady"
    if prev_metrics.views > 0:
        views_change_pct = round(
            ((cur_metrics.views - prev_metrics.views) / prev_metrics.views) * 100.0, 1
        )
        if views_change_pct >= 12.0:
            trend = "rising"
        elif views_change_pct <= -12.0:
            trend = "declining"
    elif not cur_items:
        trend = "insufficient_data"

    # Separate Shorts/Reels from long-form videos (E-7) in one O(n) pass
    shorts: list[ContentMetricsItem] = []
    long_form: list[ContentMetricsItem] = []
    for item in items:
        if item.kind in ("short", "reel") or (0 < item.duration_s <= 60):
            shorts.append(item)
        else:
            long_form.append(item)
    format_split: list[SplitSummary] = []
    for label, group in (("long_form", long_form), ("shorts", shorts)):
        if group:
            format_split.append(
                SplitSummary(
                    kind_group=label,
                    count=len(group),
                    median_views=round(float(median([g.views for g in group])), 1),
                    avg_engagement_rate=round(
                        sum(g.engagement_rate for g in group) / len(group), 4
                    ),
                )
            )

    sorted_by_views = sorted(items, key=lambda x: x.views, reverse=True)
    top_content = [
        {"id": i.id, "title": i.title, "kind": i.kind, "views": i.views, "ctr": i.ctr}
        for i in sorted_by_views[:5]
    ]
    worst_content = [
        {"id": i.id, "title": i.title, "kind": i.kind, "views": i.views, "ctr": i.ctr}
        for i in list(reversed(sorted_by_views))[:5]
    ]

    note = (
        "YouTube views and Instagram plays/reach follow different platform definitions "
        "and are kept separate."
    )
    return AnalyticsOverviewResponse(
        channel=ChannelOverviewInfo(
            id=ch.id,
            platform=ch.platform,
            handle=ch.handle,
            title=ch.title,
            provenance=ch.provenance,
            followers=latest_ch_snap.followers if latest_ch_snap else 0,
            total_views=latest_ch_snap.total_views if latest_ch_snap else cur_metrics.views,
            last_synced_at=acct.last_synced_at if acct else None,
        ),
        is_demo=(ch.provenance == "demo"),
        provenance=ch.provenance,
        period_days=days,
        current=cur_metrics,
        previous=prev_metrics,
        views_change_pct=views_change_pct,
        trend=trend,
        platform_note=note,
        format_split=format_split,
        top_content=top_content,
        worst_content=worst_content,
    )


def get_analytics_timeseries(
    db: Session,
    *,
    user_id: str,
    channel_id: str | None = None,
    platform: str | None = None,
    granularity: str = "daily",
    days: int = 56,
) -> TimeseriesResponse:
    ch = _select_user_channel(db, user_id=user_id, channel_id=channel_id, platform=platform)
    if ch is None:
        return TimeseriesResponse(
            channel_id=None,
            platform=platform,
            is_demo=False,
            granularity=granularity,
            points=[],
        )

    cutoff = datetime.now(UTC) - timedelta(days=days)
    snaps = list(
        db.scalars(
            select(ChannelSnapshot)
            .where(
                ChannelSnapshot.user_id == user_id,
                ChannelSnapshot.channel_id == ch.id,
                ChannelSnapshot.captured_at >= cutoff,
            )
            .order_by(ChannelSnapshot.captured_at.asc())
        )
    )

    items = get_channel_content_items(db, user_id=user_id, channel_id=ch.id)
    likes_by_bucket: dict[str, int] = defaultdict(int)
    views_from_items: dict[str, int] = defaultdict(int)

    def _bucket_key(dt: datetime) -> str:
        utc = _as_utc(dt)
        if granularity == "monthly":
            return utc.strftime("%Y-%m")
        if granularity == "weekly":
            iso = utc.isocalendar()
            return f"{iso.year}-W{iso.week:02d}"
        return utc.strftime("%Y-%m-%d")

    for it in items:
        if it.published_at >= cutoff:
            bk = _bucket_key(it.published_at)
            likes_by_bucket[bk] += it.likes
            views_from_items[bk] += it.views

    grouped: dict[str, tuple[int, int]] = {}
    for s in snaps:
        bk = _bucket_key(s.captured_at)
        daily_v = int(s.metrics.get("daily_views", 0)) if isinstance(s.metrics, dict) else 0
        prev_v, _ = grouped.get(bk, (0, s.followers))
        grouped[bk] = (prev_v + daily_v, s.followers)

    if not grouped and views_from_items:
        for bk, v in sorted(views_from_items.items()):
            grouped[bk] = (v, 0)

    points = [
        TimeseriesPoint(
            date=bk,
            views=vals[0] if vals[0] > 0 else views_from_items.get(bk, 0),
            followers=vals[1],
            likes=likes_by_bucket.get(bk, 0),
        )
        for bk, vals in sorted(grouped.items())
    ]

    return TimeseriesResponse(
        channel_id=ch.id,
        platform=ch.platform,
        is_demo=(ch.provenance == "demo"),
        granularity=granularity,
        points=points,
    )


def compare_periods(
    db: Session,
    *,
    user_id: str,
    channel_id: str | None = None,
    days: int = 28,
) -> ComparePeriodsResponse:
    overview = get_analytics_overview(db, user_id=user_id, channel_id=channel_id, days=days)
    eng_delta: float | None = None
    if overview.previous.engagement_rate > 0:
        eng_delta = round(
            (
                (overview.current.engagement_rate - overview.previous.engagement_rate)
                / overview.previous.engagement_rate
            )
            * 100.0,
            1,
        )
    return ComparePeriodsResponse(
        channel_id=overview.channel.id if overview.channel else None,
        current_days=days,
        current=overview.current,
        previous=overview.previous,
        views_delta_pct=overview.views_change_pct,
        engagement_delta_pct=eng_delta,
        caveat=(
            "Period comparisons reflect observed changes across upload windows and do not "
            "prove causation; topic, seasonality, and platform distribution also shift."
        ),
    )


def get_content_detail(db: Session, *, user_id: str, content_id: str) -> ContentMetricsItem:
    set_rls_user(db, user_id)
    item = db.scalar(
        select(ContentItem).where(ContentItem.id == content_id, ContentItem.user_id == user_id)
    )
    if item is None:
        raise NotFoundError("Content item not found.")
    snap = db.scalar(
        select(ContentSnapshot)
        .where(ContentSnapshot.content_id == item.id, ContentSnapshot.user_id == user_id)
        .order_by(ContentSnapshot.captured_at.desc())
    )
    views = snap.views if snap else 0
    likes = snap.likes if snap else 0
    comments = snap.comments if snap else 0
    return ContentMetricsItem(
        id=item.id,
        channel_id=item.channel_id,
        platform=item.platform,
        kind=item.kind,
        title=item.title,
        published_at=_as_utc(item.published_at),
        duration_s=item.duration_s,
        views=views,
        likes=likes,
        comments=comments,
        shares=snap.shares if snap else 0,
        saves=snap.saves if snap else 0,
        ctr=snap.ctr if snap else None,
        avg_view_duration=snap.avg_view_duration if snap else None,
        engagement_rate=round((likes + comments) / views, 4) if views > 0 else 0.0,
        provenance=item.provenance,
    )


def analyze_retention_bins(bins: list[float]) -> tuple[int | None, float | None]:
    """Find the steepest percentage drop-off point and early hook retention (at ~15% mark)."""
    if len(bins) < 5:
        return None, None
    early_idx = min(len(bins) - 1, max(1, int(len(bins) * 0.15)))
    early_ret = round(bins[early_idx], 4)

    max_drop = 0.0
    drop_idx = 0
    for idx in range(1, len(bins)):
        drop = bins[idx - 1] - bins[idx]
        if drop > max_drop:
            max_drop = drop
            drop_idx = idx
    drop_pct = int(round((drop_idx / max(1, len(bins) - 1)) * 100))
    return drop_pct, early_ret


def get_content_retention(db: Session, *, user_id: str, content_id: str) -> RetentionDetailResponse:
    set_rls_user(db, user_id)
    item = db.scalar(
        select(ContentItem).where(ContentItem.id == content_id, ContentItem.user_id == user_id)
    )
    if item is None:
        raise NotFoundError("Content item not found.")

    curve = db.scalar(
        select(RetentionCurve)
        .where(RetentionCurve.content_id == item.id, RetentionCurve.user_id == user_id)
        .order_by(RetentionCurve.captured_at.desc())
    )
    if curve is None or not curve.bins:
        reason = (
            "Instagram Graph API does not provide audience retention curves."
            if item.platform == "instagram"
            else "Retention curve is not yet available for this video."
        )
        return RetentionDetailResponse(
            content_id=item.id,
            title=item.title,
            available=False,
            reason=reason,
            bins=[],
            drop_off_pct=None,
            early_hook_retention=None,
        )

    drop_pct, early_ret = analyze_retention_bins(curve.bins)
    return RetentionDetailResponse(
        content_id=item.id,
        title=item.title,
        available=True,
        reason="Loaded from latest retention snapshot.",
        bins=curve.bins,
        drop_off_pct=drop_pct,
        early_hook_retention=early_ret,
    )
