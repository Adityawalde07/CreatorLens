"""YouTube OAuth, Data API v3, and Analytics API client (D-2, D-3, D-4).

# UNVERIFIED against live API: implemented from official YouTube Data API v3 and
# YouTube Analytics API documentation; verify live payloads with real credentials.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

import httpx

from app.core.config import get_settings
from app.core.errors import ExternalServiceError, QuotaExceededError

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105
GOOGLE_REVOKE_URL = "https://oauth2.googleapis.com/revoke"
YOUTUBE_DATA_BASE = "https://www.googleapis.com/youtube/v3"
YOUTUBE_ANALYTICS_BASE = "https://youtubeanalytics.googleapis.com/v2"


class TokenRevokedError(ExternalServiceError):
    """Raised when Google returns invalid_grant or 401 indicating revoked/expired access."""

    def __init__(self, detail: str = "YouTube permission expired or was revoked.") -> None:
        super().__init__(detail, status_code=401, error_code="permission_expired")


@dataclass
class TokenExchangeResult:
    access_token: str
    refresh_token: str | None
    expires_in: int
    scopes: list[str]


def build_youtube_authorize_url(*, state: str, code_challenge: str) -> str:
    settings = get_settings()
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": settings.YOUTUBE_SCOPES,
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
        "access_type": "offline",
        "prompt": "consent",
        "include_granted_scopes": "true",
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


class YouTubeAPIClient:
    """Thin wrapper around Google OAuth + YouTube Data v3 + YouTube Analytics APIs."""

    def __init__(self, http_client: httpx.Client | None = None) -> None:
        self._client = http_client

    def _get_client(self) -> httpx.Client:
        return self._client or httpx.Client(timeout=20.0)

    def _should_close(self) -> bool:
        return self._client is None

    def exchange_code(self, *, code: str, code_verifier: str) -> TokenExchangeResult:
        settings = get_settings()
        client = self._get_client()
        try:
            resp = client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "code": code,
                    "code_verifier": code_verifier,
                    "grant_type": "authorization_code",
                    "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                },
            )
            self._handle_auth_error(resp)
            data = resp.json()
            scopes = str(data.get("scope", settings.YOUTUBE_SCOPES)).split()
            return TokenExchangeResult(
                access_token=str(data["access_token"]),
                refresh_token=data.get("refresh_token"),
                expires_in=int(data.get("expires_in", 3600)),
                scopes=scopes,
            )
        finally:
            if self._should_close():
                client.close()

    def refresh_access_token(self, *, refresh_token: str) -> TokenExchangeResult:
        settings = get_settings()
        client = self._get_client()
        try:
            resp = client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
            )
            self._handle_auth_error(resp)
            data = resp.json()
            scopes = str(data.get("scope", settings.YOUTUBE_SCOPES)).split()
            return TokenExchangeResult(
                access_token=str(data["access_token"]),
                refresh_token=data.get("refresh_token") or refresh_token,
                expires_in=int(data.get("expires_in", 3600)),
                scopes=scopes,
            )
        finally:
            if self._should_close():
                client.close()

    def revoke_token(self, *, token: str) -> None:
        client = self._get_client()
        try:
            client.post(GOOGLE_REVOKE_URL, params={"token": token})
        except Exception:  # noqa: S110
            pass  # Best-effort provider revocation on disconnect
        finally:
            if self._should_close():
                client.close()

    def fetch_channel(self, *, access_token: str) -> dict[str, Any]:
        """# UNVERIFIED against live API: YouTube Data API v3 channels.list(mine=true)."""
        client = self._get_client()
        try:
            resp = client.get(
                f"{YOUTUBE_DATA_BASE}/channels",
                params={"part": "snippet,statistics,contentDetails", "mine": "true"},
                headers={"Authorization": f"Bearer {access_token}"},
            )
            self._handle_api_error(resp)
            items = resp.json().get("items", [])
            if not items:
                raise ExternalServiceError("No YouTube channel found on this Google account.")
            ch = items[0]
            snippet = ch.get("snippet", {})
            stats = ch.get("statistics", {})
            uploads_playlist = (
                ch.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
            )
            return {
                "external_id": ch["id"],
                "title": snippet.get("title", "YouTube Channel"),
                "handle": snippet.get("customUrl") or f"@{ch['id']}",
                "followers": int(stats.get("subscriberCount", 0)),
                "total_views": int(stats.get("viewCount", 0)),
                "uploads_playlist_id": uploads_playlist,
            }
        finally:
            if self._should_close():
                client.close()

    def fetch_recent_videos(
        self, *, access_token: str, uploads_playlist_id: str, max_results: int = 25
    ) -> list[dict[str, Any]]:
        """# UNVERIFIED against live API: playlistItems.list + videos.list."""
        client = self._get_client()
        try:
            pl_resp = client.get(
                f"{YOUTUBE_DATA_BASE}/playlistItems",
                params={
                    "part": "contentDetails",
                    "playlistId": uploads_playlist_id,
                    "maxResults": max_results,
                },
                headers={"Authorization": f"Bearer {access_token}"},
            )
            self._handle_api_error(pl_resp)
            video_ids = [
                it["contentDetails"]["videoId"]
                for it in pl_resp.json().get("items", [])
                if "contentDetails" in it and "videoId" in it["contentDetails"]
            ]
            if not video_ids:
                return []

            vid_resp = client.get(
                f"{YOUTUBE_DATA_BASE}/videos",
                params={
                    "part": "snippet,contentDetails,statistics",
                    "id": ",".join(video_ids),
                },
                headers={"Authorization": f"Bearer {access_token}"},
            )
            self._handle_api_error(vid_resp)
            results: list[dict[str, Any]] = []
            for item in vid_resp.json().get("items", []):
                snippet = item.get("snippet", {})
                stats = item.get("statistics", {})
                thumbs = snippet.get("thumbnails", {})
                thumb_url = (
                    thumbs.get("high", {}).get("url")
                    or thumbs.get("medium", {}).get("url")
                    or thumbs.get("default", {}).get("url")
                )
                results.append(
                    {
                        "external_id": item["id"],
                        "title": snippet.get("title", "Untitled"),
                        "description": snippet.get("description", ""),
                        "published_at": snippet.get("publishedAt"),
                        "tags": snippet.get("tags", []),
                        "duration_iso": item.get("contentDetails", {}).get("duration", "PT0S"),
                        "thumbnail_ref": thumb_url,
                        "views": int(stats.get("viewCount", 0)),
                        "likes": int(stats.get("likeCount", 0)),
                        "comments": int(stats.get("commentCount", 0)),
                    }
                )
            return results
        finally:
            if self._should_close():
                client.close()

    def fetch_video_analytics(
        self,
        *,
        access_token: str,
        video_id: str,
        start_date: str,
        end_date: str,
    ) -> dict[str, Any]:
        """# UNVERIFIED against live API: YouTube Analytics reports.query."""
        client = self._get_client()
        try:
            resp = client.get(
                f"{YOUTUBE_ANALYTICS_BASE}/reports",
                params={
                    "ids": "channel==MINE",
                    "startDate": start_date,
                    "endDate": end_date,
                    "metrics": "views,estimatedMinutesWatched,averageViewDuration,shares",
                    "filters": f"video=={video_id}",
                },
                headers={"Authorization": f"Bearer {access_token}"},
            )
            self._handle_api_error(resp)
            rows = resp.json().get("rows", [])
            if not rows:
                return {"available": False}
            row = rows[0]
            return {
                "available": True,
                "views": int(row[0]),
                "estimated_minutes_watched": float(row[1]),
                "avg_view_duration": float(row[2]),
                "shares": int(row[3]) if len(row) > 3 else 0,
            }
        finally:
            if self._should_close():
                client.close()

    def fetch_retention_curve(
        self,
        *,
        access_token: str,
        video_id: str,
        start_date: str,
        end_date: str,
    ) -> list[float] | None:
        """# UNVERIFIED against live API: audienceWatchRatio by elapsedVideoTimeRatio."""
        client = self._get_client()
        try:
            resp = client.get(
                f"{YOUTUBE_ANALYTICS_BASE}/reports",
                params={
                    "ids": "channel==MINE",
                    "startDate": start_date,
                    "endDate": end_date,
                    "dimensions": "elapsedVideoTimeRatio",
                    "metrics": "audienceWatchRatio",
                    "filters": f"video=={video_id}",
                },
                headers={"Authorization": f"Bearer {access_token}"},
            )
            self._handle_api_error(resp)
            rows = resp.json().get("rows", [])
            if not rows:
                return None
            return [round(float(r[1]), 4) for r in rows[:100]]
        finally:
            if self._should_close():
                client.close()

    @staticmethod
    def _handle_auth_error(resp: httpx.Response) -> None:
        if resp.status_code < 400:
            return
        try:
            err = resp.json().get("error", "")
        except Exception:
            err = ""
        if err == "invalid_grant" or resp.status_code in (400, 401):
            raise TokenRevokedError("YouTube OAuth grant is invalid or revoked.")
        raise ExternalServiceError(f"Google OAuth error ({resp.status_code}).")

    @staticmethod
    def _handle_api_error(resp: httpx.Response) -> None:
        if resp.status_code < 400:
            return
        if resp.status_code == 401:
            raise TokenRevokedError()
        if resp.status_code in (403, 429):
            body_text = resp.text.lower()
            if "quota" in body_text or "ratelimit" in body_text or resp.status_code == 429:
                raise QuotaExceededError("YouTube API quota exceeded. Sync paused.")
            if "insufficient" in body_text or "forbidden" in body_text:
                raise TokenRevokedError("YouTube API permissions were revoked or insufficient.")
        raise ExternalServiceError(f"YouTube API request failed ({resp.status_code}).")
