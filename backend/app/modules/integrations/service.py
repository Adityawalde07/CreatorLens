"""Integration orchestration service: connect, callback, disconnect, list."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import set_rls_user
from app.core.errors import AppError, ForbiddenError, NotFoundError
from app.modules.analytics.models import Channel, ContentItem
from app.modules.auth.audit import record_audit_event
from app.modules.ingestion.sync import sync_connected_account
from app.modules.integrations.instagram_client import (
    INSTAGRAM_SCOPES,
    InstagramAPIClient,
    build_instagram_authorize_url,
)
from app.modules.integrations.models import ConnectedAccount, OAuthToken
from app.modules.integrations.oauth import (
    consume_oauth_state,
    create_oauth_state,
    generate_pkce_pair,
)
from app.modules.integrations.schemas import (
    ChannelSummary,
    ConnectedAccountResponse,
)
from app.modules.integrations.token_vault import decrypt_token, encrypt_token
from app.modules.integrations.youtube_client import (
    YouTubeAPIClient,
    build_youtube_authorize_url,
)

SUPPORTED_PLATFORMS = ("youtube", "instagram")


def _validate_platform(platform: str) -> str:
    p = platform.lower().strip()
    if p not in SUPPORTED_PLATFORMS:
        raise AppError(f"Unsupported platform '{platform}'.", status_code=400)
    if p == "instagram" and not get_settings().FEATURE_INSTAGRAM:
        raise ForbiddenError(
            "Instagram integration is currently disabled behind a feature flag "
            "pending Meta App Review."
        )
    return p


def list_user_integrations(db: Session, user_id: str) -> list[ConnectedAccountResponse]:
    set_rls_user(db, user_id)
    accounts = list(
        db.scalars(
            select(ConnectedAccount)
            .where(ConnectedAccount.user_id == user_id)
            .order_by(ConnectedAccount.created_at.desc())
        )
    )
    channels = list(db.scalars(select(Channel).where(Channel.user_id == user_id)))
    by_account: dict[str, list[ChannelSummary]] = {}
    for ch in channels:
        by_account.setdefault(ch.account_id, []).append(ChannelSummary.model_validate(ch))

    return [
        ConnectedAccountResponse(
            id=acct.id,
            platform=acct.platform,
            external_id=acct.external_id,
            scopes=acct.scopes,
            status=acct.status,
            provenance=acct.provenance,
            last_synced_at=acct.last_synced_at,
            error_reason=acct.error_reason,
            channels=by_account.get(acct.id, []),
        )
        for acct in accounts
    ]


def start_connect_flow(*, user_id: str, platform: str) -> dict[str, str]:
    p = _validate_platform(platform)
    settings = get_settings()
    verifier, challenge = generate_pkce_pair()
    state = create_oauth_state(user_id=user_id, platform=p, code_verifier=verifier)

    if settings.INTEGRATIONS_MODE == "mock":
        callback_url = (
            f"{settings.APP_BASE_URL}/api/v1/integrations/{p}/callback?code=mock_code&state={state}"
        )
        return {
            "platform": p,
            "mode": "mock",
            "auth_url": callback_url,
            "state": state,
        }

    if p == "youtube":
        auth_url = build_youtube_authorize_url(state=state, code_challenge=challenge)
    else:
        auth_url = build_instagram_authorize_url(state=state)
    return {
        "platform": p,
        "mode": "live",
        "auth_url": auth_url,
        "state": state,
    }


def complete_connect_callback(
    db: Session,
    *,
    user_id: str,
    platform: str,
    code: str,
    state: str,
    yt_client: YouTubeAPIClient | None = None,
    ig_client: InstagramAPIClient | None = None,
    ip: str | None = None,
) -> dict[str, object]:
    p = _validate_platform(platform)
    code_verifier = consume_oauth_state(
        state=state,
        expected_user_id=user_id,
        expected_platform=p,
    )
    settings = get_settings()
    set_rls_user(db, user_id)
    now = datetime.now(UTC)

    if settings.INTEGRATIONS_MODE == "mock":
        access_plain = f"mock_access_{p}_{user_id[:8]}"
        refresh_plain = f"mock_refresh_{p}_{user_id[:8]}"
        scopes = ["demo:read_only"]
        expires_in = 3600
        provenance = "demo"
        external_id = f"demo_{p}_{user_id[:8]}"
    else:
        provenance = "api"
        if p == "youtube":
            yt = yt_client or YouTubeAPIClient()
            tok = yt.exchange_code(code=code, code_verifier=code_verifier)
            ch = yt.fetch_channel(access_token=tok.access_token)
            external_id = ch["external_id"]
        else:
            ig = ig_client or InstagramAPIClient()
            tok = ig.exchange_code(code=code)
            ig_acct = ig.fetch_professional_account(access_token=tok.access_token)
            external_id = ig_acct["external_id"]
        access_plain = tok.access_token
        refresh_plain = tok.refresh_token or ""
        scopes = tok.scopes or (
            settings.YOUTUBE_SCOPES.split() if p == "youtube" else INSTAGRAM_SCOPES
        )
        expires_in = tok.expires_in

    account = db.scalar(
        select(ConnectedAccount).where(
            ConnectedAccount.user_id == user_id,
            ConnectedAccount.platform == p,
            ConnectedAccount.external_id == external_id,
        )
    )
    if account is None:
        account = ConnectedAccount(
            user_id=user_id,
            platform=p,
            external_id=external_id,
            scopes=scopes,
            status="active",
            provenance=provenance,
        )
        db.add(account)
        db.flush()
    else:
        account.scopes = scopes
        account.status = "active"
        account.error_reason = None

    key_id, access_enc = encrypt_token(access_plain)
    refresh_enc = encrypt_token(refresh_plain)[1] if refresh_plain else None
    token_row = db.scalar(select(OAuthToken).where(OAuthToken.account_id == account.id))
    if token_row is None:
        db.add(
            OAuthToken(
                user_id=user_id,
                account_id=account.id,
                access_enc=access_enc,
                refresh_enc=refresh_enc,
                key_id=key_id,
                expires_at=now + timedelta(seconds=expires_in),
            )
        )
    else:
        token_row.access_enc = access_enc
        token_row.refresh_enc = refresh_enc
        token_row.key_id = key_id
        token_row.expires_at = now + timedelta(seconds=expires_in)

    record_audit_event(
        db,
        user_id=user_id,
        action="integrations.connected",
        target=account.id,
        ip=ip,
        meta={"platform": p, "provenance": provenance},
    )
    db.commit()
    db.refresh(account)

    return sync_connected_account(
        db, account=account, yt_client=yt_client, ig_client=ig_client, ip=ip
    )


def get_user_account(db: Session, *, user_id: str, account_id: str) -> ConnectedAccount:
    set_rls_user(db, user_id)
    account = db.scalar(
        select(ConnectedAccount).where(
            ConnectedAccount.id == account_id,
            ConnectedAccount.user_id == user_id,
        )
    )
    if account is None:
        raise NotFoundError("Connected account not found.")
    return account


def disconnect_account(
    db: Session,
    *,
    user_id: str,
    account_id: str,
    delete_data: bool = False,
    yt_client: YouTubeAPIClient | None = None,
    ip: str | None = None,
) -> dict[str, object]:
    account = get_user_account(db, user_id=user_id, account_id=account_id)
    token_row = db.scalar(select(OAuthToken).where(OAuthToken.account_id == account.id))

    if token_row is not None:
        if account.platform == "youtube" and account.provenance == "api":
            raw_tok = decrypt_token(token_row.key_id, token_row.refresh_enc or token_row.access_enc)
            (yt_client or YouTubeAPIClient()).revoke_token(token=raw_tok)
        db.delete(token_row)

    account.status = "revoked"
    account.error_reason = "Disconnected by user."

    if delete_data:
        channel_ids = list(db.scalars(select(Channel.id).where(Channel.account_id == account.id)))
        if channel_ids:
            db.execute(delete(ContentItem).where(ContentItem.channel_id.in_(channel_ids)))
            db.execute(delete(Channel).where(Channel.id.in_(channel_ids)))
        db.delete(account)

    record_audit_event(
        db,
        user_id=user_id,
        action="integrations.disconnected",
        target=account_id,
        ip=ip,
        meta={"delete_data": delete_data},
    )
    db.commit()
    return {
        "account_id": account_id,
        "status": "disconnected",
        "data_deleted": delete_data,
    }
