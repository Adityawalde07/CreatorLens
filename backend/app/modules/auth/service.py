"""Authentication, session rotation, 2FA, profile, and consent business logic."""

from __future__ import annotations

import base64
import io
import secrets
from datetime import UTC, datetime, timedelta

import pyotp
import qrcode
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.constants import PRODUCT_NAME
from app.core.db import set_rls_user
from app.core.errors import ConflictError, NotFoundError, UnauthorizedError
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_ip,
    hash_password,
    hash_token,
    validate_password_strength,
    verify_password,
)
from app.modules.auth import repository as repo
from app.modules.auth.audit import record_audit_event
from app.modules.auth.email import send_password_reset_email, send_verification_email
from app.modules.auth.models import EmailToken, SessionRecord, User, UserProfile
from app.modules.auth.schemas import ConsentsUpdateRequest, ProfileUpdateRequest
from app.modules.integrations.token_vault import decrypt_token, encrypt_token
from app.modules.privacy.models import Consent


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def register_user(
    db: Session,
    *,
    email: str,
    password: str,
    display_name: str,
    ip: str | None = None,
) -> User:
    normalized_email = email.lower().strip()
    if repo.get_user_by_email(db, normalized_email) is not None:
        raise ConflictError("An account with this email already exists.")

    validate_password_strength(password, normalized_email)

    user = User(
        email=normalized_email,
        password_hash=hash_password(password),
        status="active",
    )
    db.add(user)
    db.flush()

    set_rls_user(db, user.id)

    profile = UserProfile(
        user_id=user.id,
        display_name=display_name.strip() or "Creator",
    )
    db.add(profile)

    # Privacy rule: shared model training is OFF by default and separately recorded.
    db.add(Consent(user_id=user.id, type="model_training", granted=False, version="v1.0"))
    db.add(Consent(user_id=user.id, type="weekly_emails", granted=True, version="v1.0"))

    raw_token = generate_opaque_token(32)
    db.add(
        EmailToken(
            user_id=user.id,
            purpose="verify_email",
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(UTC) + timedelta(hours=24),
        )
    )
    record_audit_event(db, user_id=user.id, action="auth.register", ip=ip)
    db.commit()
    db.refresh(user)

    send_verification_email(user.email, raw_token)
    return user


def verify_email_token(db: Session, *, token: str, ip: str | None = None) -> User:
    token_row = repo.get_email_token_by_hash(db, hash_token(token), "verify_email")
    now = datetime.now(UTC)
    if token_row is None or token_row.used_at is not None or _as_utc(token_row.expires_at) < now:
        raise UnauthorizedError("Verification link is invalid or has expired.")

    user = repo.get_user_by_id(db, token_row.user_id)
    if user is None:
        raise NotFoundError("Account not found.")

    set_rls_user(db, user.id)
    user.email_verified_at = now
    token_row.used_at = now
    record_audit_event(db, user_id=user.id, action="auth.verify_email", ip=ip)
    db.commit()
    db.refresh(user)
    return user


def resend_verification(db: Session, *, email: str, ip: str | None = None) -> None:
    user = repo.get_user_by_email(db, email)
    if user is None or user.email_verified_at is not None:
        return
    set_rls_user(db, user.id)
    raw_token = generate_opaque_token(32)
    db.add(
        EmailToken(
            user_id=user.id,
            purpose="verify_email",
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(UTC) + timedelta(hours=24),
        )
    )
    record_audit_event(db, user_id=user.id, action="auth.resend_verification", ip=ip)
    db.commit()
    send_verification_email(user.email, raw_token)


def login_user(
    db: Session,
    *,
    email: str,
    password: str,
    totp_code: str | None = None,
    recovery_code: str | None = None,
    user_agent: str | None = None,
    ip: str | None = None,
) -> tuple[User, SessionRecord, str, str, str]:
    settings = get_settings()
    user = repo.get_user_by_email(db, email)
    now = datetime.now(UTC)

    if user is None or user.status == "deleted":
        raise UnauthorizedError("Invalid email or password.")

    if user.locked_until is not None and _as_utc(user.locked_until) > now:
        raise UnauthorizedError(
            "Account temporarily locked due to repeated failed attempts. Try again later."
        )

    if not verify_password(password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= 5:
            backoff_s = min(900, 60 * (2 ** (user.failed_login_attempts - 5)))
            user.locked_until = now + timedelta(seconds=backoff_s)
        set_rls_user(db, user.id)
        record_audit_event(db, user_id=user.id, action="auth.login_failed", ip=ip)
        db.commit()
        raise UnauthorizedError("Invalid email or password.")

    if user.totp_enabled:
        verified_2fa = False
        if totp_code and user.totp_secret_enc:
            key_id, cipher = user.totp_secret_enc.split(":", 1)
            secret = decrypt_token(key_id, cipher)
            verified_2fa = pyotp.TOTP(secret).verify(totp_code.strip(), valid_window=1)
        elif recovery_code and user.totp_recovery_hashes:
            code_hash = hash_token(recovery_code.strip().upper())
            if code_hash in user.totp_recovery_hashes:
                user.totp_recovery_hashes = [h for h in user.totp_recovery_hashes if h != code_hash]
                verified_2fa = True

        if not verified_2fa:
            raise UnauthorizedError(
                "Two-factor authentication code is required or invalid.",
                extra={"two_factor_required": True},
            )

    set_rls_user(db, user.id)
    user.failed_login_attempts = 0
    user.locked_until = None

    raw_refresh = generate_opaque_token(48)
    session = SessionRecord(
        user_id=user.id,
        refresh_hash=hash_token(raw_refresh),
        user_agent=(user_agent or "")[:512] or None,
        ip_hash=hash_ip(ip),
        expires_at=now + timedelta(days=settings.SESSION_REFRESH_TTL_DAYS),
    )
    db.add(session)
    db.flush()

    access_token = create_access_token(user.id, session.id)
    csrf_token = generate_opaque_token(24)
    record_audit_event(db, user_id=user.id, action="auth.login", target=session.id, ip=ip)
    db.commit()
    db.refresh(session)
    return user, session, access_token, raw_refresh, csrf_token


def refresh_user_session(
    db: Session,
    *,
    raw_refresh: str,
    user_agent: str | None = None,
    ip: str | None = None,
) -> tuple[User, SessionRecord, str, str, str]:
    settings = get_settings()
    now = datetime.now(UTC)
    old_session = repo.get_session_by_refresh_hash(db, hash_token(raw_refresh))
    if old_session is None:
        raise UnauthorizedError("Invalid refresh session.")

    set_rls_user(db, old_session.user_id)

    # Reuse detection: presenting an already-rotated/revoked refresh token revokes the whole family.
    if old_session.revoked_at is not None:
        repo.revoke_session_family(db, old_session.family_id)
        record_audit_event(
            db,
            user_id=old_session.user_id,
            action="auth.refresh_reuse_detected",
            target=old_session.family_id,
            ip=ip,
        )
        db.commit()
        raise UnauthorizedError("Refresh token reuse detected. Please log in again.")

    if _as_utc(old_session.expires_at) < now:
        old_session.revoked_at = now
        db.commit()
        raise UnauthorizedError("Refresh session expired.")

    user = repo.get_user_by_id(db, old_session.user_id)
    if user is None or user.status == "deleted":
        raise UnauthorizedError("Account unavailable.")

    old_session.revoked_at = now
    new_raw_refresh = generate_opaque_token(48)
    new_session = SessionRecord(
        user_id=user.id,
        family_id=old_session.family_id,
        refresh_hash=hash_token(new_raw_refresh),
        user_agent=(user_agent or old_session.user_agent or "")[:512] or None,
        ip_hash=hash_ip(ip),
        expires_at=now + timedelta(days=settings.SESSION_REFRESH_TTL_DAYS),
    )
    db.add(new_session)
    db.flush()

    access_token = create_access_token(user.id, new_session.id)
    csrf_token = generate_opaque_token(24)
    record_audit_event(db, user_id=user.id, action="auth.refresh", target=new_session.id, ip=ip)
    db.commit()
    db.refresh(new_session)
    return user, new_session, access_token, new_raw_refresh, csrf_token


def logout_session(db: Session, *, user_id: str, session_id: str, ip: str | None = None) -> None:
    set_rls_user(db, user_id)
    session = repo.get_session_by_id_for_user(db, session_id, user_id)
    if session is not None and session.revoked_at is None:
        session.revoked_at = datetime.now(UTC)
        record_audit_event(db, user_id=user_id, action="auth.logout", target=session.id, ip=ip)
        db.commit()


def request_password_reset(db: Session, *, email: str, ip: str | None = None) -> None:
    user = repo.get_user_by_email(db, email)
    if user is None or user.status == "deleted":
        return
    set_rls_user(db, user.id)
    raw_token = generate_opaque_token(32)
    db.add(
        EmailToken(
            user_id=user.id,
            purpose="reset_password",
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(UTC) + timedelta(minutes=15),
        )
    )
    record_audit_event(db, user_id=user.id, action="auth.forgot_password", ip=ip)
    db.commit()
    send_password_reset_email(user.email, raw_token)


def reset_password(db: Session, *, token: str, new_password: str, ip: str | None = None) -> None:
    token_row = repo.get_email_token_by_hash(db, hash_token(token), "reset_password")
    now = datetime.now(UTC)
    if token_row is None or token_row.used_at is not None or _as_utc(token_row.expires_at) < now:
        raise UnauthorizedError("Password reset link is invalid or has expired.")

    user = repo.get_user_by_id(db, token_row.user_id)
    if user is None:
        raise NotFoundError("Account not found.")

    validate_password_strength(new_password, user.email)
    set_rls_user(db, user.id)
    user.password_hash = hash_password(new_password)
    user.failed_login_attempts = 0
    user.locked_until = None
    token_row.used_at = now
    repo.revoke_all_user_sessions(db, user.id)
    record_audit_event(db, user_id=user.id, action="auth.reset_password", ip=ip)
    db.commit()


def setup_totp(db: Session, *, user: User, ip: str | None = None) -> tuple[str, str, list[str]]:
    set_rls_user(db, user.id)
    secret = pyotp.random_base32()
    key_id, cipher = encrypt_token(secret)
    recovery_codes = [secrets.token_hex(4).upper() for _ in range(8)]
    user.totp_secret_enc = f"{key_id}:{cipher}"
    user.totp_recovery_hashes = [hash_token(code) for code in recovery_codes]
    user.totp_enabled = False
    record_audit_event(db, user_id=user.id, action="auth.2fa.setup", ip=ip)
    db.commit()

    uri = pyotp.TOTP(secret).provisioning_uri(name=user.email, issuer_name=PRODUCT_NAME)
    img = qrcode.make(uri)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    qr_data_url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    return uri, qr_data_url, recovery_codes


def verify_and_enable_totp(db: Session, *, user: User, code: str, ip: str | None = None) -> None:
    if not user.totp_secret_enc:
        raise UnauthorizedError("Two-factor setup has not been started.")
    key_id, cipher = user.totp_secret_enc.split(":", 1)
    secret = decrypt_token(key_id, cipher)
    if not pyotp.TOTP(secret).verify(code.strip(), valid_window=1):
        raise UnauthorizedError("Invalid authenticator code.")
    set_rls_user(db, user.id)
    user.totp_enabled = True
    record_audit_event(db, user_id=user.id, action="auth.2fa.enabled", ip=ip)
    db.commit()


def disable_totp(
    db: Session, *, user: User, password: str, code: str, ip: str | None = None
) -> None:
    if not verify_password(password, user.password_hash):
        raise UnauthorizedError("Invalid password.")
    if not user.totp_enabled or not user.totp_secret_enc:
        raise UnauthorizedError("Two-factor authentication is not enabled.")
    key_id, cipher = user.totp_secret_enc.split(":", 1)
    secret = decrypt_token(key_id, cipher)
    if not pyotp.TOTP(secret).verify(code.strip(), valid_window=1):
        raise UnauthorizedError("Invalid authenticator code.")
    set_rls_user(db, user.id)
    user.totp_enabled = False
    user.totp_secret_enc = None
    user.totp_recovery_hashes = None
    record_audit_event(db, user_id=user.id, action="auth.2fa.disabled", ip=ip)
    db.commit()


def revoke_session_by_id(
    db: Session, *, user_id: str, session_id: str, ip: str | None = None
) -> None:
    set_rls_user(db, user_id)
    session = repo.get_session_by_id_for_user(db, session_id, user_id)
    if session is None:
        raise NotFoundError("Session not found.")
    session.revoked_at = datetime.now(UTC)
    record_audit_event(db, user_id=user_id, action="auth.session.revoked", target=session_id, ip=ip)
    db.commit()


def get_or_create_profile(db: Session, user_id: str) -> UserProfile:
    set_rls_user(db, user_id)
    profile = repo.get_profile_by_user_id(db, user_id)
    if profile is None:
        profile = UserProfile(user_id=user_id, display_name="Creator")
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def update_profile(db: Session, user_id: str, payload: ProfileUpdateRequest) -> UserProfile:
    profile = get_or_create_profile(db, user_id)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile


def update_consents(
    db: Session, *, user_id: str, payload: ConsentsUpdateRequest, ip: str | None = None
) -> list[Consent]:
    set_rls_user(db, user_id)
    now = datetime.now(UTC)
    for item in payload.consents:
        existing = repo.get_consent_by_type(db, user_id, item.type)
        if existing is None:
            db.add(
                Consent(
                    user_id=user_id,
                    type=item.type,
                    granted=item.granted,
                    version=item.version,
                    at=now,
                )
            )
        else:
            existing.granted = item.granted
            existing.version = item.version
            existing.at = now
    record_audit_event(db, user_id=user_id, action="privacy.consents.updated", ip=ip)
    db.commit()
    return repo.list_consents_for_user(db, user_id)
