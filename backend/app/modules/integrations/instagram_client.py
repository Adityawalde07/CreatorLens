"""Instagram / Meta OAuth and Insights client (D-9, D-10).

# UNVERIFIED against live API: ships behind FEATURE_INSTAGRAM=false until Meta App Review.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

import httpx

from app.core.config import get_settings
from app.core.errors import ExternalServiceError, ForbiddenError
from app.modules.integrations.youtube_client import TokenExchangeResult, TokenRevokedError

META_AUTH_URL = "https://www.facebook.com/v21.0/dialog/oauth"
META_TOKEN_URL = "https://graph.facebook.com/v21.0/oauth/access_token"  # noqa: S105
META_GRAPH_BASE = "https://graph.facebook.com/v21.0"
INSTAGRAM_SCOPES = ["instagram_basic", "instagram_manage_insights", "pages_show_list"]


def build_instagram_authorize_url(*, state: str) -> str:
    settings = get_settings()
    params = {
        "client_id": settings.META_APP_ID,
        "redirect_uri": settings.META_REDIRECT_URI,
        "scope": ",".join(INSTAGRAM_SCOPES),
        "response_type": "code",
        "state": state,
    }
    return f"{META_AUTH_URL}?{urlencode(params)}"


class InstagramAPIClient:
    """Thin Meta Graph API client for Professional Instagram accounts."""

    def __init__(self, http_client: httpx.Client | None = None) -> None:
        self._client = http_client

    def _get_client(self) -> httpx.Client:
        return self._client or httpx.Client(timeout=20.0)

    def _should_close(self) -> bool:
        return self._client is None

    def exchange_code(self, *, code: str) -> TokenExchangeResult:
        settings = get_settings()
        client = self._get_client()
        try:
            resp = client.get(
                META_TOKEN_URL,
                params={
                    "client_id": settings.META_APP_ID,
                    "client_secret": settings.META_APP_SECRET,
                    "redirect_uri": settings.META_REDIRECT_URI,
                    "code": code,
                },
            )
            if resp.status_code >= 400:
                raise TokenRevokedError("Meta OAuth authorization failed or expired.")
            data = resp.json()
            return TokenExchangeResult(
                access_token=str(data["access_token"]),
                refresh_token=None,
                expires_in=int(data.get("expires_in", 5184000)),
                scopes=INSTAGRAM_SCOPES,
            )
        finally:
            if self._should_close():
                client.close()

    def fetch_professional_account(self, *, access_token: str) -> dict[str, Any]:
        """# UNVERIFIED against live API: verify IG Business/Creator account via Facebook Pages."""
        client = self._get_client()
        try:
            resp = client.get(
                f"{META_GRAPH_BASE}/me/accounts",
                params={
                    "fields": "id,name,instagram_business_account{id,username,followers_count}"
                },
                headers={"Authorization": f"Bearer {access_token}"},
            )
            if resp.status_code == 401:
                raise TokenRevokedError("Instagram access token expired or revoked.")
            if resp.status_code >= 400:
                raise ExternalServiceError(f"Meta Graph API error ({resp.status_code}).")
            pages = resp.json().get("data", [])
            for page in pages:
                ig = page.get("instagram_business_account")
                if ig:
                    return {
                        "external_id": ig["id"],
                        "handle": f"@{ig.get('username', ig['id'])}",
                        "title": ig.get("username", "Instagram Creator"),
                        "followers": int(ig.get("followers_count", 0)),
                    }
            raise ForbiddenError(
                "No Instagram Professional (Business or Creator) account was found "
                "linked to your Meta account."
            )
        finally:
            if self._should_close():
                client.close()

    def fetch_media_with_insights(
        self, *, access_token: str, ig_user_id: str, limit: int = 25
    ) -> list[dict[str, Any]]:
        """# UNVERIFIED against live API: fetch media & insights normalized cleanly."""
        client = self._get_client()
        try:
            resp = client.get(
                f"{META_GRAPH_BASE}/{ig_user_id}/media",
                params={
                    "fields": "id,caption,media_type,timestamp,like_count,comments_count",
                    "limit": limit,
                },
                headers={"Authorization": f"Bearer {access_token}"},
            )
            if resp.status_code == 401:
                raise TokenRevokedError("Instagram access token expired or revoked.")
            if resp.status_code >= 400:
                raise ExternalServiceError(f"Meta Graph API media error ({resp.status_code}).")
            items = []
            for m in resp.json().get("data", []):
                media_id = m["id"]
                ins_resp = client.get(
                    f"{META_GRAPH_BASE}/{media_id}/insights",
                    params={"metric": "reach,saved,shares,views"},
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                metrics_map: dict[str, int] = {}
                if ins_resp.status_code == 200:
                    for metric in ins_resp.json().get("data", []):
                        vals = metric.get("values", [])
                        if vals:
                            metrics_map[metric["name"]] = int(vals[0].get("value", 0))
                caption = m.get("caption") or "Instagram Post"
                media_type = str(m.get("media_type", "REEL")).lower()
                kind = "reel" if "reel" in media_type or media_type == "video" else "post"
                items.append(
                    {
                        "external_id": media_id,
                        "kind": kind,
                        "title": caption[:120],
                        "description": caption,
                        "published_at": m.get("timestamp"),
                        "views": metrics_map.get("views", metrics_map.get("reach", 0)),
                        "likes": int(m.get("like_count", 0)),
                        "comments": int(m.get("comments_count", 0)),
                        "shares": metrics_map.get("shares", 0),
                        "saves": metrics_map.get("saved", 0),
                        "reach": metrics_map.get("reach", 0),
                    }
                )
            return items
        finally:
            if self._should_close():
                client.close()
