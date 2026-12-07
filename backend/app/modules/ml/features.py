"""Strictly time-aware pre-publish feature engineering with zero leakage (F-1)."""

from __future__ import annotations

import re
from datetime import timedelta
from statistics import median
from typing import Any

import numpy as np
import pandas as pd

from app.modules.analytics.schemas import ContentMetricsItem

FEATURE_COLUMNS = [
    "weekday",
    "hour_block",
    "days_since_prev_upload",
    "uploads_prev_7d",
    "uploads_prev_30d",
    "duration_s",
    "is_short",
    "title_length",
    "has_number",
    "has_question",
    "has_devanagari",
    "rolling_median_prev_5",
    "rolling_median_prev_10",
    "recent_trend_ratio",
]

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")


def extract_pre_publish_features(
    items: list[ContentMetricsItem],
    *,
    as_of_cutoff_check: bool = True,
) -> pd.DataFrame:
    """Compute features for each item using ONLY items published strictly BEFORE it.

    `as_of_cutoff_check` enforces strict monotonic ordering so future views never leak.
    """
    if not items:
        return pd.DataFrame()

    ordered = sorted(items, key=lambda x: x.published_at)
    rows: list[dict[str, Any]] = []

    for idx, item in enumerate(ordered):
        prior = ordered[:idx]
        if as_of_cutoff_check:
            prior = [p for p in prior if p.published_at < item.published_at]

        pub = item.published_at
        if prior:
            prev_dt = prior[-1].published_at
            days_since_prev = max(0.0, (pub - prev_dt).total_seconds() / 86400.0)
            uploads_7d = sum(1 for p in prior if p.published_at >= pub - timedelta(days=7))
            uploads_30d = sum(1 for p in prior if p.published_at >= pub - timedelta(days=30))
            prev_views = [float(p.views) for p in prior]
            med_5 = float(median(prev_views[-5:]))
            med_10 = float(median(prev_views[-10:]))
            trend_ratio = (med_5 / med_10) if med_10 > 0 else 1.0
        else:
            days_since_prev = 7.0
            uploads_7d = 0
            uploads_30d = 0
            med_5 = 0.0
            med_10 = 0.0
            trend_ratio = 1.0

        is_short = 1 if (item.kind in ("short", "reel") or 0 < item.duration_s <= 60) else 0
        rows.append(
            {
                "content_id": item.id,
                "published_at": pub,
                "title": item.title,
                "weekday": pub.weekday(),
                "hour_block": pub.hour // 4,
                "days_since_prev_upload": round(days_since_prev, 3),
                "uploads_prev_7d": uploads_7d,
                "uploads_prev_30d": uploads_30d,
                "duration_s": item.duration_s,
                "is_short": is_short,
                "title_length": len(item.title),
                "has_number": 1 if any(ch.isdigit() for ch in item.title) else 0,
                "has_question": 1 if "?" in item.title else 0,
                "has_devanagari": 1 if _DEVANAGARI_RE.search(item.title) else 0,
                "rolling_median_prev_5": round(med_5, 2),
                "rolling_median_prev_10": round(med_10, 2),
                "recent_trend_ratio": round(trend_ratio, 4),
                "target_views": float(item.views),
                "target_log_views": float(np.log1p(max(0, item.views))),
                "target_engagement": float(item.engagement_rate),
                "target_above_median": 1 if (med_10 > 0 and item.views >= med_10) else 0,
            }
        )

    return pd.DataFrame(rows)


def extract_draft_features(
    history: list[ContentMetricsItem],
    *,
    title: str,
    duration_s: int,
    kind: str,
    planned_at: Any,
) -> pd.DataFrame:
    """Build a single-row feature DataFrame for an unpublished draft idea."""
    ordered = sorted(history, key=lambda x: x.published_at)
    if ordered:
        days_since_prev = max(
            0.0, (planned_at - ordered[-1].published_at).total_seconds() / 86400.0
        )
        uploads_7d = sum(1 for p in ordered if p.published_at >= planned_at - timedelta(days=7))
        uploads_30d = sum(1 for p in ordered if p.published_at >= planned_at - timedelta(days=30))
        prev_views = [float(p.views) for p in ordered]
        med_5 = float(median(prev_views[-5:]))
        med_10 = float(median(prev_views[-10:]))
        trend_ratio = (med_5 / med_10) if med_10 > 0 else 1.0
    else:
        days_since_prev, uploads_7d, uploads_30d, med_5, med_10, trend_ratio = (
            7.0,
            0,
            0,
            0.0,
            0.0,
            1.0,
        )

    is_short = 1 if (kind in ("short", "reel") or 0 < duration_s <= 60) else 0
    return pd.DataFrame(
        [
            {
                "weekday": planned_at.weekday(),
                "hour_block": planned_at.hour // 4,
                "days_since_prev_upload": round(days_since_prev, 3),
                "uploads_prev_7d": uploads_7d,
                "uploads_prev_30d": uploads_30d,
                "duration_s": duration_s,
                "is_short": is_short,
                "title_length": len(title),
                "has_number": 1 if any(ch.isdigit() for ch in title) else 0,
                "has_question": 1 if "?" in title else 0,
                "has_devanagari": 1 if _DEVANAGARI_RE.search(title) else 0,
                "rolling_median_prev_5": round(med_5, 2),
                "rolling_median_prev_10": round(med_10, 2),
                "recent_trend_ratio": round(trend_ratio, 4),
            }
        ]
    )
