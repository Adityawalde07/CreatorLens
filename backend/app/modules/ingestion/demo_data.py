"""Deterministic synthetic demo data generator (always tagged provenance='demo')."""

from __future__ import annotations

import math
import random
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_session_factory, set_rls_user
from app.modules.analytics.models import (
    Channel,
    ChannelSnapshot,
    ContentItem,
    ContentSnapshot,
    PublicComment,
    RetentionCurve,
)
from app.modules.auth.service import register_user
from app.modules.integrations.models import ConnectedAccount

_SAMPLE_TOPICS = [
    ("5 Camera Settings Every Beginner Creator Misses", "video", 540, 0.042, 1.0),
    ("How I Edit 10-Minute Videos in 90 Minutes", "video", 620, 0.056, 1.25),
    ("Lighting Under 2000 Rupees: Real Desk Test", "video", 480, 0.064, 1.45),
    ("Stop Doing This in Your First 15 Seconds", "short", 42, 0.051, 1.3),
    ("My Honest 30-Day Upload Retrospective", "video", 710, 0.031, 0.72),
    ("Audio Cleanup Workflow for Small Rooms", "video", 510, 0.049, 1.15),
    ("Why Beginners Quit After Video 12", "video", 640, 0.038, 0.92),
    ("Quick Hook Formula for Hindi Tech Shorts", "short", 38, 0.058, 1.35),
    ("Thumbnail Contrast Test: Before and After", "video", 430, 0.068, 1.55),
    ("Creator Desk Tour on a Student Budget", "video", 590, 0.045, 1.05),
]

_SAMPLE_COMMENTS = [
    "Audio quality is much clearer in this video, thank you!",
    "Bhai editing workflow pe ek detailed Hinglish video banao please",
    "खूप छान माहिती दिली आहे, lighting tips मला उपयोगी पडल्या.",
    "Can you share what mic you used at 2:30? The room echo was gone.",
    "ये settings beginners के लिए बहुत helpful हैं, अगला video कब आएगा?",
    "First 20 seconds felt a bit slow, got really useful after minute 1.",
]


def seed_demo_channel_for_user(
    db: Session,
    *,
    user_id: str,
    platform: str = "youtube",
    video_count: int = 34,
    account_id: str | None = None,
) -> Channel:
    """Create a deterministic, clearly-flagged demo channel and historical snapshots for a user."""
    set_rls_user(db, user_id)
    existing = db.scalar(
        select(Channel).where(
            Channel.user_id == user_id,
            Channel.platform == platform,
            Channel.provenance == "demo",
        )
    )
    if existing is not None:
        return existing

    rng = random.Random(f"creatorlens-demo-{user_id}-{platform}")  # noqa: S311
    now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)

    account = None
    if account_id:
        account = db.scalar(
            select(ConnectedAccount).where(
                ConnectedAccount.id == account_id,
                ConnectedAccount.user_id == user_id,
            )
        )
    if account is None:
        account = db.scalar(
            select(ConnectedAccount).where(
                ConnectedAccount.user_id == user_id,
                ConnectedAccount.platform == platform,
                ConnectedAccount.provenance == "demo",
            )
        )
    if account is None:
        account = ConnectedAccount(
            user_id=user_id,
            platform=platform,
            external_id=f"demo_{platform}_{user_id[:8]}",
            scopes=["demo:read_only"],
            status="active",
            provenance="demo",
            last_synced_at=now,
        )
        db.add(account)
        db.flush()

    handle = "@asha_learns_tech" if platform == "youtube" else "@rohan_reels_lab"
    title = "Asha Tech & Studio (Demo data)" if platform == "youtube" else "Rohan Reels (Demo data)"
    channel = Channel(
        user_id=user_id,
        account_id=account.id,
        platform=platform,
        external_id=account.external_id,
        handle=handle,
        title=title,
        provenance="demo",
    )
    db.add(channel)
    db.flush()

    # 70 daily channel snapshots with mild growth and realistic noise
    total_views = 28000
    followers = 480
    for day_offset in range(69, -1, -1):
        day_ts = now - timedelta(days=day_offset)
        daily_views = rng.randint(140, 420)
        if day_offset < 14:
            # Slight recent dip so diagnosis rules have clear recent signal
            daily_views = int(daily_views * 0.65)
        total_views += daily_views
        followers += rng.randint(1, 5)
        db.add(
            ChannelSnapshot(
                user_id=user_id,
                channel_id=channel.id,
                captured_at=day_ts,
                followers=followers,
                total_views=total_views,
                metrics={"daily_views": daily_views, "demo": True, "label": "Demo data"},
                provenance="demo",
            )
        )

    # Publish 34 items over ~160 days with a 19-day gap to trigger irregular uploads
    day_cursor = 165
    for idx in range(video_count):
        topic_title, kind, duration_s, base_ctr, mult = _SAMPLE_TOPICS[idx % len(_SAMPLE_TOPICS)]
        if platform == "instagram":
            kind = "reel" if idx % 3 != 0 else "post"
        gap = rng.randint(3, 5)
        if idx == video_count - 4:
            gap = 19  # Deliberate irregularity window
        day_cursor = max(1, day_cursor - gap)
        pub_hour = rng.choice([10, 14, 18, 19, 20])
        pub_at = (now - timedelta(days=day_cursor)).replace(hour=pub_hour)

        # Recent 6 videos have lower CTR & steeper dropoff to provide realistic diagnostic evidence
        is_recent = idx >= video_count - 6
        views = int(rng.randint(350, 1400) * mult * (0.62 if is_recent else 1.0))
        ctr = round(max(0.015, base_ctr * (0.68 if is_recent else 1.0)), 4)
        impressions = int(views / max(ctr, 0.02))
        likes = int(views * rng.uniform(0.032, 0.068))
        comments_cnt = int(likes * rng.uniform(0.08, 0.22))
        shares = int(likes * rng.uniform(0.05, 0.18))
        saves = int(likes * rng.uniform(0.10, 0.30))
        avg_dur = round(duration_s * (0.28 if is_recent else rng.uniform(0.42, 0.58)), 1)

        item = ContentItem(
            user_id=user_id,
            channel_id=channel.id,
            platform=platform,
            external_id=f"demo_item_{platform}_{idx + 1}",
            kind=kind,
            title=f"{topic_title} #{idx + 1}",
            description="Synthetic demo content item for offline testing and exploration.",
            published_at=pub_at,
            duration_s=duration_s,
            tags=["creator-tips", "beginner", "demo-data"],
            provenance="demo",
        )
        db.add(item)
        db.flush()

        # Two snapshots (early 24h + latest) so append-only history exists
        db.add(
            ContentSnapshot(
                user_id=user_id,
                content_id=item.id,
                captured_at=pub_at + timedelta(hours=24),
                views=max(20, int(views * 0.35)),
                likes=max(2, int(likes * 0.35)),
                comments=max(0, int(comments_cnt * 0.35)),
                shares=max(0, int(shares * 0.3)),
                saves=max(0, int(saves * 0.3)),
                impressions=max(100, int(impressions * 0.35)),
                ctr=ctr,
                avg_view_duration=avg_dur,
                metrics={"window": "24h", "demo": True},
                provenance="demo",
            )
        )
        db.add(
            ContentSnapshot(
                user_id=user_id,
                content_id=item.id,
                captured_at=now,
                views=views,
                likes=likes,
                comments=comments_cnt,
                shares=shares,
                saves=saves,
                impressions=impressions,
                ctr=ctr if platform == "youtube" else None,
                avg_view_duration=avg_dur if platform == "youtube" else None,
                metrics={"demo": True, "label": "Demo data"},
                provenance="demo",
            )
        )

        # 100-bin retention curve for YouTube videos
        if platform == "youtube":
            decay = 2.4 if is_recent else 1.25
            bins = [
                round(max(0.05, min(1.0, math.exp(-decay * (b / 99.0)) * 0.96)), 4)
                for b in range(100)
            ]
            db.add(
                RetentionCurve(
                    user_id=user_id,
                    content_id=item.id,
                    captured_at=now,
                    bins=bins,
                    provenance="demo",
                )
            )

        if idx >= video_count - 5:
            for c_idx in range(2):
                db.add(
                    PublicComment(
                        user_id=user_id,
                        content_id=item.id,
                        author_hash=f"demo_author_{(idx + c_idx) % 5}",
                        text=_SAMPLE_COMMENTS[(idx + c_idx) % len(_SAMPLE_COMMENTS)],
                        published_at=pub_at + timedelta(hours=c_idx + 2),
                        provenance="demo",
                    )
                )

    db.commit()
    db.refresh(channel)
    return channel


def build_public_demo_overview() -> dict[str, Any]:
    """Return unauthenticated public Demo Mode summary (no DB user required)."""
    return {
        "is_demo": True,
        "provenance": "demo",
        "label": "Demo data",
        "disclaimer": (
            "This view uses clearly labelled synthetic Demo data so you can explore "
            "CreatorLens AI before connecting your own channel."
        ),
        "channel": {
            "platform": "youtube",
            "title": "Asha Tech & Studio (Demo data)",
            "handle": "@asha_learns_tech",
            "followers": 692,
            "total_views": 44280,
        },
        "overview": {
            "period": "last_28_days",
            "views": 6420,
            "likes": 348,
            "comments": 54,
            "subscribers_gained": 42,
            "views_change_pct": -18.4,
        },
        "sample_findings": [
            {
                "code": "low_early_retention",
                "problem": (
                    "Viewers are leaving your recent videos earlier than in your earlier uploads."
                ),
                "confidence": "medium",
                "evidence": (
                    "Recent 6 videos averaged 28% retention vs 48% baseline (last 28 days)."
                ),
                "action": (
                    "Deliver the core promise within the first 15 seconds before channel intros."
                ),
                "monitor_metric": "avg_view_duration",
            },
            {
                "code": "irregular_uploads",
                "problem": "Upload gaps stretched up to 19 days recently.",
                "confidence": "high",
                "evidence": "Longest gap in last 60 days: 19 days vs typical 4 days.",
                "action": "Aim for a sustainable 1-2 uploads per week with pre-batched scripts.",
                "monitor_metric": "upload_consistency",
            },
        ],
    }


def seed_default_demo_user() -> str:
    """Create or retrieve the local demo user and seed YouTube demo data."""
    settings = get_settings()
    if not settings.DEMO_MODE_ENABLED:
        raise RuntimeError("DEMO_MODE_ENABLED is false")

    db = get_session_factory()()
    try:
        from app.modules.auth.repository import get_user_by_email

        demo_email = "demo@creatorlens.local"
        user = get_user_by_email(db, demo_email)
        if user is None:
            import os
            import secrets

            demo_pw = os.environ.get("DEMO_USER_PASSWORD") or secrets.token_urlsafe(18)
            user = register_user(
                db,
                email=demo_email,
                password=demo_pw,
                display_name="Asha (Demo Creator)",
            )
            user.email_verified_at = datetime.now(UTC)
            db.commit()
            db.refresh(user)
        seed_demo_channel_for_user(db, user_id=user.id, platform="youtube")
        return user.id
    finally:
        db.close()
