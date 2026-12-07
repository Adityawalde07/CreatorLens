"""Generic OAuth 2.0 state and PKCE helper (D-1)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import threading
import time
from typing import Any

import redis

from app.core.config import get_settings
from app.core.errors import AppError

_STATE_TTL_S = 600
_LOCAL_STATE_STORE: dict[str, tuple[float, dict[str, Any]]] = {}
_LOCK = threading.Lock()


def generate_pkce_pair() -> tuple[str, str]:
    """Return (code_verifier, code_challenge_s256) per RFC 7636."""
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def _sign_state(payload_b64: str) -> str:
    secret = get_settings().SECRET_KEY.encode("utf-8")
    return hmac.new(secret, payload_b64.encode("ascii"), hashlib.sha256).hexdigest()


def create_oauth_state(
    *,
    user_id: str,
    platform: str,
    code_verifier: str,
) -> str:
    """Issue a short-lived, HMAC-signed, single-use OAuth state bound to user_id and platform."""
    nonce = secrets.token_urlsafe(24)
    exp = int(time.time()) + _STATE_TTL_S
    data = {"nonce": nonce, "uid": user_id, "platform": platform, "exp": exp}
    payload_b64 = base64.urlsafe_b64encode(json.dumps(data).encode("utf-8")).decode("ascii")
    sig = _sign_state(payload_b64)
    state = f"{payload_b64}.{sig}"

    stored = {"uid": user_id, "platform": platform, "code_verifier": code_verifier, "exp": exp}
    settings = get_settings()
    if settings.APP_ENV != "test":
        try:
            client = redis.Redis.from_url(
                settings.REDIS_URL, socket_connect_timeout=0.5, socket_timeout=0.5
            )
            client.setex(f"oauth_state:{nonce}", _STATE_TTL_S, json.dumps(stored))
            client.close()
            return state
        except Exception:  # noqa: S110
            pass

    with _LOCK:
        _LOCAL_STATE_STORE[nonce] = (float(exp), stored)
    return state


def consume_oauth_state(
    *,
    state: str,
    expected_user_id: str,
    expected_platform: str,
) -> str:
    """Validate and consume OAuth state; return the bound PKCE code_verifier."""
    if "." not in state:
        raise AppError(
            "Invalid OAuth state format.", status_code=400, error_code="invalid_oauth_state"
        )
    payload_b64, sig = state.split(".", 1)
    expected_sig = _sign_state(payload_b64)
    if not hmac.compare_digest(sig, expected_sig):
        raise AppError(
            "OAuth state signature mismatch.", status_code=400, error_code="invalid_oauth_state"
        )

    try:
        payload = json.loads(base64.urlsafe_b64decode(payload_b64.encode("ascii")).decode("utf-8"))
    except Exception as exc:
        raise AppError(
            "Malformed OAuth state.", status_code=400, error_code="invalid_oauth_state"
        ) from exc

    if int(payload.get("exp", 0)) < int(time.time()):
        raise AppError(
            "OAuth state expired. Please reconnect.",
            status_code=400,
            error_code="expired_oauth_state",
        )
    if payload.get("uid") != expected_user_id or payload.get("platform") != expected_platform:
        raise AppError(
            "OAuth state does not match current user or platform.",
            status_code=403,
            error_code="oauth_state_mismatch",
        )

    nonce = str(payload.get("nonce", ""))
    settings = get_settings()
    stored: dict[str, Any] | None = None

    if settings.APP_ENV != "test":
        try:
            client = redis.Redis.from_url(
                settings.REDIS_URL, socket_connect_timeout=0.5, socket_timeout=0.5
            )
            raw = client.getdel(f"oauth_state:{nonce}")
            client.close()
            if raw:
                stored = json.loads(raw)
        except Exception:  # noqa: S110
            pass

    if stored is None:
        with _LOCK:
            entry = _LOCAL_STATE_STORE.pop(nonce, None)
            if entry is not None and entry[0] >= time.time():
                stored = entry[1]

    if stored is None:
        raise AppError(
            "OAuth state was already used or expired.",
            status_code=400,
            error_code="invalid_oauth_state",
        )
    return str(stored["code_verifier"])
