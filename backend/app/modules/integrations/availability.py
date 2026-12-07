"""Metric availability map and plain-language explanations (D-8)."""

from __future__ import annotations

from typing import Any

METRIC_AVAILABILITY: dict[str, dict[str, dict[str, Any]]] = {
    "youtube": {
        "views": {"available": True, "reason": "Provided by YouTube Data & Analytics APIs."},
        "likes": {"available": True, "reason": "Provided by YouTube Data API v3."},
        "comments": {"available": True, "reason": "Provided by YouTube Data API v3."},
        "avg_view_duration": {
            "available": True,
            "reason": "Provided by YouTube Analytics API (averageViewDuration).",
        },
        "retention_curve": {
            "available": True,
            "reason": (
                "Provided by YouTube Analytics audienceWatchRatio report; "
                "new or very low-view videos may return empty bins until YouTube processes them."
            ),
        },
        "ctr": {
            "available": False,
            "reason": (
                "YouTube Analytics API does not always expose thumbnail impressions CTR "
                "for all query combinations or low-impression videos; upload YouTube Studio CSV "
                "to fill CTR when missing."
            ),
        },
        "saves": {
            "available": False,
            "reason": "YouTube does not expose private playlist saves per video via API.",
        },
    },
    "instagram": {
        "views": {
            "available": True,
            "reason": (
                "Mapped from Reels plays / video views (definition differs from YouTube views)."
            ),
        },
        "reach": {
            "available": True,
            "reason": "Unique accounts reached; available only for Professional accounts.",
        },
        "saves": {
            "available": True,
            "reason": "Provided by Instagram Insights for Professional accounts.",
        },
        "shares": {"available": True, "reason": "Provided by Instagram Insights for Reels/Posts."},
        "ctr": {
            "available": False,
            "reason": "Instagram does not provide thumbnail click-through rate (CTR).",
        },
        "retention_curve": {
            "available": False,
            "reason": "Instagram Graph API does not expose 100-bin audience retention curves.",
        },
    },
}


def get_availability_for_platform(platform: str) -> dict[str, dict[str, Any]]:
    return METRIC_AVAILABILITY.get(platform, {})
