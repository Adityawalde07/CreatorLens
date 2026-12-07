"""HTTP router for /charts/* matplotlib heatmap endpoints with per-user caching (E-9)."""

from __future__ import annotations

import threading
import time

import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db, set_rls_user
from app.modules.analytics.models import ContentItem, RetentionCurve
from app.modules.analytics.service import _select_user_channel, get_channel_content_items
from app.modules.auth.deps import get_current_user
from app.modules.auth.models import User
from app.modules.reports.heatmaps import (
    correlation_heatmap,
    empty_chart_image,
    posting_time_heatmap,
    retention_heatmap,
    upload_calendar_heatmap,
)

charts_router = APIRouter(prefix="/charts", tags=["charts"])

_CACHE_TTL_S = 300
_CHART_CACHE: dict[str, tuple[float, bytes]] = {}
_CACHE_LOCK = threading.Lock()


def _cached_chart(cache_key: str, builder: object) -> Response:
    now = time.time()
    with _CACHE_LOCK:
        hit = _CHART_CACHE.get(cache_key)
        if hit is not None and hit[0] > now:
            return Response(content=hit[1], media_type="image/png")

    png_bytes = builder()  # type: ignore[operator]
    with _CACHE_LOCK:
        if len(_CHART_CACHE) > 256:
            _CHART_CACHE.clear()
        _CHART_CACHE[cache_key] = (now + _CACHE_TTL_S, png_bytes)
    return Response(content=png_bytes, media_type="image/png")


def _build_items_df(
    db: Session, *, user_id: str, channel_id: str | None, platform: str | None
) -> tuple[str, pd.DataFrame]:
    ch = _select_user_channel(db, user_id=user_id, channel_id=channel_id, platform=platform)
    if ch is None:
        return "none", pd.DataFrame()
    items = get_channel_content_items(db, user_id=user_id, channel_id=ch.id)
    if not items:
        return f"{ch.id}:0", pd.DataFrame()
    df = pd.DataFrame(
        [
            {
                "published_at": i.published_at,
                "views": i.views,
                "likes": i.likes,
                "comments": i.comments,
                "duration_min": round(i.duration_s / 60.0, 2),
                "engagement_pct": round(i.engagement_rate * 100.0, 2),
                "ctr_pct": round(i.ctr * 100.0, 2) if i.ctr is not None else np.nan,
            }
            for i in items
        ]
    )
    key = f"{ch.id}:{len(items)}:{max(i.published_at.timestamp() for i in items):.0f}"
    return key, df


@charts_router.get("/posting-time")
def chart_posting_time(
    channel_id: str | None = Query(default=None),
    platform: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    sig, df = _build_items_df(db, user_id=user.id, channel_id=channel_id, platform=platform)
    return _cached_chart(
        f"pt:{user.id}:{sig}",
        lambda: posting_time_heatmap(df),
    )


@charts_router.get("/correlation")
def chart_correlation(
    channel_id: str | None = Query(default=None),
    platform: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    sig, df = _build_items_df(db, user_id=user.id, channel_id=channel_id, platform=platform)
    cols = ["views", "likes", "comments", "duration_min", "engagement_pct", "ctr_pct"]
    return _cached_chart(
        f"corr:{user.id}:{sig}",
        lambda: correlation_heatmap(df, cols),
    )


@charts_router.get("/upload-calendar")
def chart_upload_calendar(
    channel_id: str | None = Query(default=None),
    platform: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    sig, df = _build_items_df(db, user_id=user.id, channel_id=channel_id, platform=platform)
    dates = (
        df["published_at"] if "published_at" in df.columns else pd.Series(dtype="datetime64[ns]")
    )
    return _cached_chart(
        f"cal:{user.id}:{sig}",
        lambda: upload_calendar_heatmap(dates),
    )


@charts_router.get("/retention")
def chart_retention(
    channel_id: str | None = Query(default=None),
    platform: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    set_rls_user(db, user.id)
    ch = _select_user_channel(db, user_id=user.id, channel_id=channel_id, platform=platform)
    if ch is None:
        return Response(
            content=empty_chart_image(
                "Where viewers drop off, video by video",
                "Connect a channel first to view retention heatmaps.",
            ),
            media_type="image/png",
        )

    rows = list(
        db.execute(
            select(ContentItem.title, RetentionCurve.bins)
            .join(RetentionCurve, RetentionCurve.content_id == ContentItem.id)
            .where(ContentItem.channel_id == ch.id, ContentItem.user_id == user.id)
            .order_by(ContentItem.published_at.desc())
            .limit(10)
        )
    )
    if not rows:
        return Response(
            content=empty_chart_image(
                "Where viewers drop off, video by video",
                "No retention curves recorded for this channel yet.",
            ),
            media_type="image/png",
        )

    labels = [str(r[0])[:28] for r in rows]
    padded = [(r[1][:100] + [0.0] * max(0, 100 - len(r[1]))) for r in rows]
    curves = np.array(padded, dtype=float)
    return _cached_chart(
        f"ret:{user.id}:{ch.id}:{len(rows)}",
        lambda: retention_heatmap(curves, labels),
    )
