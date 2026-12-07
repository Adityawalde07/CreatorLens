"""Password hashing, JWT access tokens, opaque token hashing, CSRF, and security headers."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.core.config import get_settings
from app.core.errors import AppError, UnauthorizedError

_COMMON_BREACHED_PASSWORDS = frozenset(
    {
        "1234567890",
        "123456789012",
        "password123",
        "password1234",
        "qwerty1234",
        "qwertyuiop",
        "letmein123",
        "welcome123",
        "admin12345",
        "creatorlens",
        "iloveyou123",
    }
)

_MIN_PASSWORD_LEN = 10


def get_password_hasher() -> PasswordHasher:
    settings = get_settings()
    return PasswordHasher(
        time_cost=settings.ARGON2_TIME_COST,
        memory_cost=settings.ARGON2_MEMORY_COST,
        parallelism=settings.ARGON2_PARALLELISM,
    )


def validate_password_strength(password: str, email: str | None = None) -> None:
    """Validate password length and reject common breached passwords (no composition tricks)."""
    if len(password) < _MIN_PASSWORD_LEN:
        raise AppError(
            f"Password must be at least {_MIN_PASSWORD_LEN} characters long.",
            status_code=422,
            error_code="weak_password",
        )
    if len(password) > 128:
        raise AppError(
            "Password must not exceed 128 characters.",
            status_code=422,
            error_code="weak_password",
        )
    lowered = password.lower()
    if lowered in _COMMON_BREACHED_PASSWORDS:
        raise AppError(
            "This password appears in common breach lists. Please choose a less common password.",
            status_code=422,
            error_code="breached_password",
        )
    if email:
        local = email.split("@", 1)[0].lower()
        if len(local) >= 4 and local in lowered:
            raise AppError(
                "Password must not contain your email name.",
                status_code=422,
                error_code="weak_password",
            )


def hash_password(password: str) -> str:
    return get_password_hasher().hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return get_password_hasher().verify(password_hash, password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def generate_opaque_token(nbytes: int = 48) -> str:
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    """Hash opaque tokens (refresh tokens, email/reset tokens, recovery codes)."""
    secret = get_settings().SECRET_KEY.encode("utf-8")
    return hmac.new(secret, token.encode("utf-8"), hashlib.sha256).hexdigest()


def hash_ip(ip: str | None) -> str | None:
    if not ip:
        return None
    secret = get_settings().SECRET_KEY.encode("utf-8")
    return hmac.new(secret, ip.encode("utf-8"), hashlib.sha256).hexdigest()[:32]


def create_access_token(user_id: str, session_id: str) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": user_id,
        "sid": session_id,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.SESSION_ACCESS_TTL_MIN)).timestamp()),
        "type": "access",
    }
    return str(jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256"))


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise UnauthorizedError("Invalid or expired access token.") from exc
    if payload.get("type") != "access" or not payload.get("sub"):
        raise UnauthorizedError("Invalid access token payload.")
    return dict(payload)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach security headers and CSP to every HTTP response."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        settings = get_settings()
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "img-src 'self' data: blob:; "
            "style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; "
            f"connect-src 'self' {settings.FRONTEND_URL} {settings.APP_BASE_URL}; "
            "frame-ancestors 'none'"
        )
        if settings.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response
