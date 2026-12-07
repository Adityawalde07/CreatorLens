"""Resumable initial sync, incremental sync, and daily append-only snapshots (D-6, D-7)."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import set_rls_user
from app.core.errors import AppError, QuotaExceededError
from app.modules.analytics.models import (
    Channel,
    ChannelSnapshot,
    ContentItem,
    ContentSnapshot,
    RetentionCurve,
)
from app.modules.auth.audit import record_audit_event
from app.modules.ingestion.demo_data import seed_demo_channel_for_user
from app.modules.integrations.instagram_client import InstagramAPIClient
from app.modules.integrations.models import ConnectedAccount, OAuthToken
from app.modules.integrations.quota import consume_quota
from app.modules.integrations.token_vault import decrypt_token, encrypt_token
from app.modules.integrations.youtube_client import TokenRevokedError, YouTubeAPIClient


def _parse_iso_duration(iso_dur: str) -> int:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso_dur or "")
    if not m:
        return 0
    h = int(m.group(1) or 0)
    mins = int(m.group(2) or 0)
    s = int(m.group(3) or 0)
    return h * 3600 + mins * 60 + s


def _ensure_valid_access_token(
    db: Session,
    *,
    account: ConnectedAccount,
    yt_client: YouTubeAPIClient | None = None,
) -> str:
    token_row = db.scalar(select(OAuthToken).where(OAuthToken.account_id == account.id))
    if token_row is None:
        account.status = "expired"
        account.error_reason = "Missing OAuth token. Please reconnect."
        db.commit()
        raise TokenRevokedError("No stored token found. Please reconnect.")

    access_token = decrypt_token(token_row.key_id, token_row.access_enc)
    now = datetime.now(UTC)
    exp = token_row.expires_at
    if exp is not None:
        exp_utc = exp if exp.tzinfo else exp.replace(tzinfo=UTC)
        if exp_utc <= now + timedelta(minutes=2):
            if account.platform == "youtube" and token_row.refresh_enc:
                refresh_plain = decrypt_token(token_row.key_id, token_row.refresh_enc)
                client = yt_client or YouTubeAPIClient()
                try:
                    refreshed = client.refresh_access_token(refresh_token=refresh_plain)
                except TokenRevokedError as exc:
                    account.status = "expired"
                    account.error_reason = str(exc)
                    db.commit()
                    raise
                key_id, new_acc_enc = encrypt_token(refreshed.access_token)
                token_row.access_enc = new_acc_enc
                if refreshed.refresh_token:
                    _, new_ref_enc = encrypt_token(refreshed.refresh_token)
                    token_row.refresh_enc = new_ref_enc
                token_row.key_id = key_id
                token_row.expires_at = now + timedelta(seconds=refreshed.expires_in)
                db.flush()
                return refreshed.access_token
            account.status = "expired"
            account.error_reason = "Access token expired. Please reconnect."
            db.commit()
            raise TokenRevokedError("Access token expired. Please reconnect.")
    return access_token


def sync_connected_account(
    db: Session,
    *,
    account: ConnectedAccount,
    yt_client: YouTubeAPIClient | None = None,
    ig_client: InstagramAPIClient | None = None,
    ip: str | None = None,
) -> dict[str, object]:
    """Run resumable/incremental sync for a connected account and write append-only snapshots."""
    set_rls_user(db, account.user_id)
    settings = get_settings()
    now = datetime.now(UTC)

    if account.status == "revoked":
        raise TokenRevokedError("Account access was revoked. Please reconnect.")

    if account.provenance == "demo" or settings.INTEGRATIONS_MODE == "mock":
        channel = seed_demo_channel_for_user(
            db,
            user_id=account.user_id,
            platform=account.platform,
            account_id=account.id,
        )
        # Write a fresh append-only channel snapshot on manual sync
        latest_snap = db.scalar(
            select(ChannelSnapshot)
            .where(ChannelSnapshot.channel_id == channel.id)
            .order_by(ChannelSnapshot.captured_at.desc())
        )
        followers = (latest_snap.followers + 1) if latest_snap else 500
        total_views = (latest_snap.total_views + 45) if latest_snap else 28000
        db.add(
            ChannelSnapshot(
                user_id=account.user_id,
                channel_id=channel.id,
                captured_at=now,
                followers=followers,
                total_views=total_views,
                metrics={"daily_views": 45, "demo": True, "label": "Demo data"},
                provenance="demo",
            )
        )
        account.last_synced_at = now
        account.status = "active"
        account.error_reason = None
        record_audit_event(
            db,
            user_id=account.user_id,
            action="integrations.sync_mock",
            target=account.id,
            ip=ip,
        )
        db.commit()
        return {
            "account_id": account.id,
            "channel_id": channel.id,
            "status": "synced",
            "provenance": "demo",
            "items_synced": 0,
        }

    # Live API sync path
    try:
        consume_quota(account.platform, cost=5)
        access_token = _ensure_valid_access_token(db, account=account, yt_client=yt_client)

        if account.platform == "youtube":
            yt = yt_client or YouTubeAPIClient()
            ch_data = yt.fetch_channel(access_token=access_token)
            yt_channel = db.scalar(
                select(Channel).where(
                    Channel.user_id == account.user_id,
                    Channel.account_id == account.id,
                )
            )
            if yt_channel is None:
                yt_channel = Channel(
                    user_id=account.user_id,
                    account_id=account.id,
                    platform="youtube",
                    external_id=ch_data["external_id"],
                    handle=ch_data["handle"],
                    title=ch_data["title"],
                    provenance="api",
                )
                db.add(yt_channel)
                db.flush()
            else:
                yt_channel.title = ch_data["title"]
                yt_channel.handle = ch_data["handle"]

            db.add(
                ChannelSnapshot(
                    user_id=account.user_id,
                    channel_id=yt_channel.id,
                    captured_at=now,
                    followers=ch_data["followers"],
                    total_views=ch_data["total_views"],
                    metrics={"source": "youtube_data_v3"},
                    provenance="api",
                )
            )

            items_synced = 0
            playlist_id = ch_data.get("uploads_playlist_id")
            if playlist_id:
                videos = yt.fetch_recent_videos(
                    access_token=access_token, uploads_playlist_id=str(playlist_id)
                )
                start_date = (now - timedelta(days=90)).strftime("%Y-%m-%d")
                end_date = now.strftime("%Y-%m-%d")
                for v in videos:
                    pub_raw = v.get("published_at") or now.isoformat()
                    pub_dt = datetime.fromisoformat(str(pub_raw).replace("Z", "+00:00"))
                    dur_s = _parse_iso_duration(str(v.get("duration_iso", "")))
                    kind = "short" if 0 < dur_s <= 60 else "video"

                    item = db.scalar(
                        select(ContentItem).where(
                            ContentItem.channel_id == yt_channel.id,
                            ContentItem.external_id == v["external_id"],
                        )
                    )
                    if item is None:
                        item = ContentItem(
                            user_id=account.user_id,
                            channel_id=yt_channel.id,
                            platform="youtube",
                            external_id=v["external_id"],
                            kind=kind,
                            title=v["title"][:500],
                            description=v.get("description", ""),
                            published_at=pub_dt,
                            duration_s=dur_s,
                            tags=v.get("tags", []),
                            thumbnail_ref=v.get("thumbnail_ref"),
                            provenance="api",
                        )
                        db.add(item)
                        db.flush()

                    analytics = yt.fetch_video_analytics(
                        access_token=access_token,
                        video_id=v["external_id"],
                        start_date=start_date,
                        end_date=end_date,
                    )
                    db.add(
                        ContentSnapshot(
                            user_id=account.user_id,
                            content_id=item.id,
                            captured_at=now,
                            views=v["views"],
                            likes=v["likes"],
                            comments=v["comments"],
                            shares=int(analytics.get("shares", 0)),
                            saves=0,
                            impressions=None,
                            ctr=None,
                            avg_view_duration=analytics.get("avg_view_duration"),
                            metrics=analytics,
                            provenance="api",
                        )
                    )
                    bins = yt.fetch_retention_curve(
                        access_token=access_token,
                        video_id=v["external_id"],
                        start_date=start_date,
                        end_date=end_date,
                    )
                    if bins:
                        db.add(
                            RetentionCurve(
                                user_id=account.user_id,
                                content_id=item.id,
                                captured_at=now,
                                bins=bins,
                                provenance="api",
                            )
                        )
                    items_synced += 1

            account.last_synced_at = now
            account.status = "active"
            account.error_reason = None
            db.commit()
            return {
                "account_id": account.id,
                "channel_id": yt_channel.id,
                "status": "synced",
                "provenance": "api",
                "items_synced": items_synced,
            }

        if account.platform == "instagram":
            if not settings.FEATURE_INSTAGRAM:
                raise AppError("Instagram integration is disabled.", status_code=403)
            ig = ig_client or InstagramAPIClient()
            ig_acct = ig.fetch_professional_account(access_token=access_token)
            ig_channel = db.scalar(
                select(Channel).where(
                    Channel.user_id == account.user_id,
                    Channel.account_id == account.id,
                )
            )
            if ig_channel is None:
                ig_channel = Channel(
                    user_id=account.user_id,
                    account_id=account.id,
                    platform="instagram",
                    external_id=ig_acct["external_id"],
                    handle=ig_acct["handle"],
                    title=ig_acct["title"],
                    provenance="api",
                )
                db.add(ig_channel)
                db.flush()

            db.add(
                ChannelSnapshot(
                    user_id=account.user_id,
                    channel_id=ig_channel.id,
                    captured_at=now,
                    followers=ig_acct["followers"],
                    total_views=0,
                    metrics={"source": "instagram_graph_api"},
                    provenance="api",
                )
            )
            media = ig.fetch_media_with_insights(
                access_token=access_token, ig_user_id=ig_acct["external_id"]
            )
            for m in media:
                pub_dt = datetime.fromisoformat(
                    str(m.get("published_at") or now.isoformat()).replace("Z", "+00:00")
                )
                item = db.scalar(
                    select(ContentItem).where(
                        ContentItem.channel_id == ig_channel.id,
                        ContentItem.external_id == m["external_id"],
                    )
                )
                if item is None:
                    item = ContentItem(
                        user_id=account.user_id,
                        channel_id=ig_channel.id,
                        platform="instagram",
                        external_id=m["external_id"],
                        kind=m["kind"],
                        title=m["title"],
                        description=m.get("description", ""),
                        published_at=pub_dt,
                        duration_s=0,
                        tags=[],
                        provenance="api",
                    )
                    db.add(item)
                    db.flush()
                db.add(
                    ContentSnapshot(
                        user_id=account.user_id,
                        content_id=item.id,
                        captured_at=now,
                        views=m["views"],
                        likes=m["likes"],
                        comments=m["comments"],
                        shares=m["shares"],
                        saves=m["saves"],
                        impressions=None,
                        ctr=None,
                        avg_view_duration=None,
                        metrics={"reach": m.get("reach", 0)},
                        provenance="api",
                    )
                )
            account.last_synced_at = now
            account.status = "active"
            account.error_reason = None
            db.commit()
            return {
                "account_id": account.id,
                "channel_id": ig_channel.id,
                "status": "synced",
                "provenance": "api",
                "items_synced": len(media),
            }
        raise AppError(f"Unsupported platform: {account.platform}", status_code=400)
    except TokenRevokedError as exc:
        account.status = "expired"
        account.error_reason = str(exc)
        db.commit()
        raise
    except QuotaExceededError as exc:
        account.error_reason = str(exc)
        db.commit()
        raise
