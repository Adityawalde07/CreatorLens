"""Authentication, current_user, verified_user, and CSRF dependencies."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.db import get_db, set_rls_user
from app.core.errors import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.modules.auth import repository as repo
from app.modules.auth.models import User


@dataclass
class AuthContext:
    user: User
    session_id: str


def _extract_bearer_or_cookie(request: Request) -> tuple[str, bool]:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:].strip(), False
    cookie_token = request.cookies.get("cl_access")
    if cookie_token:
        return cookie_token, True
    raise UnauthorizedError("Authentication credentials were not provided.")


def _enforce_csrf_if_cookie(request: Request, used_cookie: bool) -> None:
    if not used_cookie:
        return
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        csrf_cookie = request.cookies.get("cl_csrf")
        csrf_header = request.headers.get("X-CSRF-Token")
        if not csrf_cookie or not csrf_header or csrf_cookie != csrf_header:
            raise ForbiddenError("CSRF token missing or invalid.")


def get_auth_context(
    request: Request,
    db: Session = Depends(get_db),
) -> AuthContext:
    token, used_cookie = _extract_bearer_or_cookie(request)
    _enforce_csrf_if_cookie(request, used_cookie)

    payload = decode_access_token(token)
    user_id = str(payload["sub"])
    session_id = str(payload.get("sid", ""))

    user = repo.get_user_by_id(db, user_id)
    if user is None or user.status == "deleted":
        raise UnauthorizedError("Account not found or inactive.")

    set_rls_user(db, user.id)
    session = repo.get_session_by_id_for_user(db, session_id, user.id)
    now = datetime.now(UTC)
    if session is None or session.revoked_at is not None:
        raise UnauthorizedError("Session has been revoked.")
    exp = session.expires_at
    if (exp if exp.tzinfo else exp.replace(tzinfo=UTC)) < now:
        raise UnauthorizedError("Session has expired.")

    return AuthContext(user=user, session_id=session.id)


def get_current_user(ctx: AuthContext = Depends(get_auth_context)) -> User:
    return ctx.user


def get_verified_user(user: User = Depends(get_current_user)) -> User:
    if user.email_verified_at is None:
        raise ForbiddenError("Please verify your email address before connecting accounts.")
    return user
