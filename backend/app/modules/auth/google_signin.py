"""Optional Google Sign-In behind FEATURE_GOOGLE_SIGNIN flag (B-10)."""

from __future__ import annotations

from datetime import UTC, datetime
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db, set_rls_user
from app.core.errors import ForbiddenError
from app.core.security import create_access_token, generate_opaque_token, hash_password, hash_token
from app.modules.auth.models import SessionRecord, User, UserProfile
from app.modules.integrations.oauth import (
    consume_oauth_state,
    create_oauth_state,
    generate_pkce_pair,
)
from app.modules.privacy.models import Consent

google_auth_router = APIRouter(prefix="/auth/google", tags=["auth"])


@google_auth_router.get("/connect")
def google_signin_start() -> dict[str, str]:
    settings = get_settings()
    if not settings.FEATURE_GOOGLE_SIGNIN:
        raise ForbiddenError("Google Sign-In is disabled behind FEATURE_GOOGLE_SIGNIN.")
    verifier, challenge = generate_pkce_pair()
    state = create_oauth_state(
        user_id="anon_signin", platform="google_signin", code_verifier=verifier
    )
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_AUTH_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    return {
        "auth_url": f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}",
        "state": state,
    }


@google_auth_router.get("/callback")
def google_signin_callback(
    code: str = Query(...),
    state: str = Query(...),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    settings = get_settings()
    if not settings.FEATURE_GOOGLE_SIGNIN:
        raise ForbiddenError("Google Sign-In is disabled behind FEATURE_GOOGLE_SIGNIN.")
    verifier = consume_oauth_state(
        state=state,
        expected_user_id="anon_signin",
        expected_platform="google_signin",
    )
    with httpx.Client(timeout=15.0) as client:
        tok_resp = client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "code": code,
                "code_verifier": verifier,
                "grant_type": "authorization_code",
                "redirect_uri": settings.GOOGLE_AUTH_REDIRECT_URI,
            },
        )
        tok_resp.raise_for_status()
        access_tok = tok_resp.json()["access_token"]
        info_resp = client.get(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {access_tok}"},
        )
        info_resp.raise_for_status()
        info = info_resp.json()

    email = str(info["email"]).lower().strip()
    sub = str(info["sub"])
    user = db.scalar(select(User).where((User.google_sub == sub) | (User.email == email)))
    if user is None:
        user = User(
            email=email,
            password_hash=hash_password(generate_opaque_token(24)),
            email_verified_at=datetime.now(UTC),
            google_sub=sub,
            status="active",
        )
        db.add(user)
        db.flush()
        set_rls_user(db, user.id)
        db.add(UserProfile(user_id=user.id, display_name=str(info.get("name", "Creator"))))
        db.add(Consent(user_id=user.id, type="model_training", granted=False, version="v1.0"))
    else:
        user.google_sub = sub
        if user.email_verified_at is None:
            user.email_verified_at = datetime.now(UTC)

    session = SessionRecord(
        user_id=user.id,
        refresh_hash=hash_token(generate_opaque_token(32)),
        expires_at=datetime.now(UTC),
    )
    db.add(session)
    db.commit()
    return {"access_token": create_access_token(user.id, session.id), "token_type": "bearer"}
