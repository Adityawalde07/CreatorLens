"""Tests for OAuth PKCE/state, mock connect/sync/disconnect, live respx fixtures, and tenant isolation."""

from __future__ import annotations

import httpx
import pytest
import respx
from app.core.config import get_settings
from app.modules.analytics.models import Channel, ChannelSnapshot, ContentItem
from app.modules.auth.email import clear_test_outbox
from app.modules.ingestion.sync import sync_connected_account
from app.modules.integrations.instagram_client import META_GRAPH_BASE, META_TOKEN_URL
from app.modules.integrations.models import ConnectedAccount, OAuthToken
from app.modules.integrations.quota import consume_quota, reset_local_quotas
from app.modules.integrations.youtube_client import (
    GOOGLE_TOKEN_URL,
    YOUTUBE_ANALYTICS_BASE,
    YOUTUBE_DATA_BASE,
    QuotaExceededError,
    TokenRevokedError,
    YouTubeAPIClient,
)
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from tests.conftest import register_and_verify


def test_unverified_user_cannot_connect_and_tampered_state_rejected(client: TestClient) -> None:
    clear_test_outbox()
    client.post(
        "/api/v1/auth/register",
        json={"email": "unver@example.com", "password": "StrongCreatorPass99"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "unver@example.com", "password": "StrongCreatorPass99"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    blocked = client.get("/api/v1/integrations/youtube/connect", headers=headers)
    assert blocked.status_code == 403

    # Verified user with tampered OAuth state is rejected
    auth = register_and_verify(client, email="ver@example.com")
    v_headers = {"Authorization": auth["Authorization"]}
    bad_cb = client.get(
        "/api/v1/integrations/youtube/callback",
        params={"code": "mock_code", "state": "tampered.state"},
        headers=v_headers,
    )
    assert bad_cb.status_code == 400


def test_mock_connect_sync_disconnect_and_tenant_isolation(
    client: TestClient, db_session: Session
) -> None:
    user_a = register_and_verify(client, email="yt_a@example.com")
    client.cookies.clear()
    user_b = register_and_verify(client, email="yt_b@example.com")
    client.cookies.clear()

    headers_a = {"Authorization": user_a["Authorization"]}
    headers_b = {"Authorization": user_b["Authorization"]}

    start = client.get("/api/v1/integrations/youtube/connect", headers=headers_a)
    assert start.status_code == 200
    state = start.json()["state"]

    # User B cannot redeem User A's OAuth state
    cross_cb = client.get(
        "/api/v1/integrations/youtube/callback",
        params={"code": "mock_code", "state": state},
        headers=headers_b,
    )
    assert cross_cb.status_code == 403

    # User A completes callback and gets initial demo channel synced
    cb = client.get(
        "/api/v1/integrations/youtube/callback",
        params={"code": "mock_code", "state": state},
        headers=headers_a,
    )
    assert cb.status_code == 200
    account_id = cb.json()["account_id"]

    # List integrations never exposes tokens
    listed = client.get("/api/v1/integrations", headers=headers_a)
    assert listed.status_code == 200
    raw_text = listed.text
    assert "mock_access" not in raw_text
    assert "mock_refresh" not in raw_text
    assert "access_enc" not in raw_text
    assert len(listed.json()["accounts"]) == 1

    # Sync appends snapshot without overwriting
    snaps_before = len(list(db_session.scalars(select(ChannelSnapshot))))
    sync_resp = client.post(f"/api/v1/integrations/{account_id}/sync", headers=headers_a)
    assert sync_resp.status_code == 200
    snaps_after = len(list(db_session.scalars(select(ChannelSnapshot))))
    assert snaps_after == snaps_before + 1

    # User B cannot sync or disconnect User A's account
    assert (
        client.post(f"/api/v1/integrations/{account_id}/sync", headers=headers_b).status_code == 404
    )
    assert client.delete(f"/api/v1/integrations/{account_id}", headers=headers_b).status_code == 404

    # Disconnect with delete_data=true removes tokens, channels, and content
    disc = client.delete(
        f"/api/v1/integrations/{account_id}",
        params={"delete_data": "true"},
        headers=headers_a,
    )
    assert disc.status_code == 200
    assert disc.json()["data_deleted"] is True
    assert list(db_session.scalars(select(OAuthToken))) == []
    assert list(db_session.scalars(select(Channel))) == []
    assert list(db_session.scalars(select(ContentItem))) == []


def test_youtube_live_client_fixtures_and_failures(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("INTEGRATIONS_MODE", "live")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-client")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-secret")
    get_settings.cache_clear()
    reset_local_quotas()

    from app.modules.auth.service import register_user
    from app.modules.integrations.oauth import create_oauth_state, generate_pkce_pair
    from app.modules.integrations.service import complete_connect_callback

    user = register_user(
        db_session,
        email="live_yt@example.com",
        password="StrongPassword999",
        display_name="Live YT",
    )
    verifier, _ = generate_pkce_pair()
    state = create_oauth_state(user_id=user.id, platform="youtube", code_verifier=verifier)

    with respx.mock(assert_all_called=False) as mock_http:
        mock_http.post(GOOGLE_TOKEN_URL).mock(
            return_value=httpx.Response(
                200,
                json={
                    "access_token": "live_acc_1",
                    "refresh_token": "live_ref_1",
                    "expires_in": 3600,
                    "scope": "https://www.googleapis.com/auth/youtube.readonly",
                },
            )
        )
        mock_http.get(f"{YOUTUBE_DATA_BASE}/channels").mock(
            return_value=httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "id": "UC_TEST_1",
                            "snippet": {"title": "Asha Live Channel", "customUrl": "@ashalive"},
                            "statistics": {"subscriberCount": "320", "viewCount": "14500"},
                            "contentDetails": {"relatedPlaylists": {"uploads": "UU_TEST_1"}},
                        }
                    ]
                },
            )
        )
        mock_http.get(f"{YOUTUBE_DATA_BASE}/playlistItems").mock(
            return_value=httpx.Response(
                200,
                json={"items": [{"contentDetails": {"videoId": "VID_1"}}]},
            )
        )
        mock_http.get(f"{YOUTUBE_DATA_BASE}/videos").mock(
            return_value=httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "id": "VID_1",
                            "snippet": {
                                "title": "First Live Fixture Video",
                                "description": "Testing fixture",
                                "publishedAt": "2026-10-01T12:00:00Z",
                                "tags": ["tips"],
                                "thumbnails": {
                                    "high": {"url": "https://i.ytimg.com/vi/VID_1/hq.jpg"}
                                },
                            },
                            "contentDetails": {"duration": "PT5M10S"},
                            "statistics": {
                                "viewCount": "820",
                                "likeCount": "45",
                                "commentCount": "9",
                            },
                        }
                    ]
                },
            )
        )
        mock_http.get(f"{YOUTUBE_ANALYTICS_BASE}/reports").mock(
            side_effect=[
                httpx.Response(200, json={"rows": [[820, 120.5, 142.0, 4]]}),
                httpx.Response(200, json={"rows": [[0.01, 0.95], [0.5, 0.55], [1.0, 0.25]]}),
            ]
        )

        yt = YouTubeAPIClient()
        res = complete_connect_callback(
            db_session,
            user_id=user.id,
            platform="youtube",
            code="auth-code-123",
            state=state,
            yt_client=yt,
        )
        assert res["provenance"] == "api"
        assert res["items_synced"] == 1

    # Revoked token marks ConnectedAccount expired
    account = db_session.scalar(select(ConnectedAccount).where(ConnectedAccount.user_id == user.id))
    assert account is not None
    with respx.mock() as mock_revoked:
        mock_revoked.get(f"{YOUTUBE_DATA_BASE}/channels").mock(
            return_value=httpx.Response(401, json={"error": {"message": "Invalid Credentials"}})
        )
        with pytest.raises(TokenRevokedError):
            sync_connected_account(db_session, account=account, yt_client=YouTubeAPIClient())
    db_session.refresh(account)
    assert account.status == "expired"

    get_settings.cache_clear()


def test_quota_bucket_stops_when_exhausted() -> None:
    reset_local_quotas()
    rem = consume_quota("youtube", cost=8, budget_override=10)
    assert rem == 2
    with pytest.raises(QuotaExceededError):
        consume_quota("youtube", cost=5, budget_override=10)


def test_instagram_feature_flag_and_live_fixture(
    client: TestClient, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    auth = register_and_verify(client, email="ig@example.com")
    headers = {"Authorization": auth["Authorization"]}

    # Disabled by default
    disabled = client.get("/api/v1/integrations/instagram/connect", headers=headers)
    assert disabled.status_code == 403

    # Enabled + live fixture test
    monkeypatch.setenv("FEATURE_INSTAGRAM", "true")
    monkeypatch.setenv("INTEGRATIONS_MODE", "live")
    get_settings.cache_clear()

    from app.modules.integrations.instagram_client import InstagramAPIClient
    from app.modules.integrations.oauth import create_oauth_state, generate_pkce_pair
    from app.modules.integrations.service import complete_connect_callback

    verifier, _ = generate_pkce_pair()
    state = create_oauth_state(
        user_id=auth["user_id"], platform="instagram", code_verifier=verifier
    )
    with respx.mock() as mock_ig:
        mock_ig.get(META_TOKEN_URL).mock(
            return_value=httpx.Response(200, json={"access_token": "ig_tok_1", "expires_in": 3600})
        )
        mock_ig.get(f"{META_GRAPH_BASE}/me/accounts").mock(
            return_value=httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": "PG1",
                            "instagram_business_account": {
                                "id": "IG1",
                                "username": "rohan_reels",
                                "followers_count": 900,
                            },
                        }
                    ]
                },
            )
        )
        mock_ig.get(f"{META_GRAPH_BASE}/IG1/media").mock(
            return_value=httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": "M1",
                            "caption": "Reel Lighting Tip",
                            "media_type": "REEL",
                            "timestamp": "2026-10-02T10:00:00Z",
                            "like_count": 60,
                            "comments_count": 8,
                        }
                    ]
                },
            )
        )
        mock_ig.get(f"{META_GRAPH_BASE}/M1/insights").mock(
            return_value=httpx.Response(
                200,
                json={
                    "data": [
                        {"name": "reach", "values": [{"value": 1200}]},
                        {"name": "saved", "values": [{"value": 19}]},
                        {"name": "shares", "values": [{"value": 11}]},
                        {"name": "views", "values": [{"value": 1450}]},
                    ]
                },
            )
        )
        res = complete_connect_callback(
            db_session,
            user_id=auth["user_id"],
            platform="instagram",
            code="ig-code",
            state=state,
            ig_client=InstagramAPIClient(),
        )
        assert res["items_synced"] == 1
        assert res["provenance"] == "api"

    get_settings.cache_clear()
