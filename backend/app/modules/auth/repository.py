"""Database queries for auth, sessions, profiles, email tokens, and consents."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modules.auth.models import EmailToken, SessionRecord, User, UserProfile
from app.modules.privacy.models import Consent


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.lower().strip()))


def get_user_by_id(db: Session, user_id: str) -> User | None:
    return db.scalar(select(User).where(User.id == user_id))


def get_profile_by_user_id(db: Session, user_id: str) -> UserProfile | None:
    return db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))


def get_email_token_by_hash(db: Session, token_hash: str, purpose: str) -> EmailToken | None:
    return db.scalar(
        select(EmailToken).where(
            EmailToken.token_hash == token_hash,
            EmailToken.purpose == purpose,
        )
    )


def get_session_by_refresh_hash(db: Session, refresh_hash: str) -> SessionRecord | None:
    return db.scalar(select(SessionRecord).where(SessionRecord.refresh_hash == refresh_hash))


def get_session_by_id_for_user(db: Session, session_id: str, user_id: str) -> SessionRecord | None:
    return db.scalar(
        select(SessionRecord).where(
            SessionRecord.id == session_id,
            SessionRecord.user_id == user_id,
        )
    )


def list_sessions_for_user(db: Session, user_id: str) -> list[SessionRecord]:
    return list(
        db.scalars(
            select(SessionRecord)
            .where(SessionRecord.user_id == user_id)
            .order_by(SessionRecord.created_at.desc())
        )
    )


def revoke_session_family(db: Session, family_id: str) -> None:
    now = datetime.now(UTC)
    db.execute(
        update(SessionRecord)
        .where(SessionRecord.family_id == family_id, SessionRecord.revoked_at.is_(None))
        .values(revoked_at=now)
    )


def revoke_all_user_sessions(db: Session, user_id: str) -> None:
    now = datetime.now(UTC)
    db.execute(
        update(SessionRecord)
        .where(SessionRecord.user_id == user_id, SessionRecord.revoked_at.is_(None))
        .values(revoked_at=now)
    )


def list_consents_for_user(db: Session, user_id: str) -> list[Consent]:
    return list(
        db.scalars(select(Consent).where(Consent.user_id == user_id).order_by(Consent.type.asc()))
    )


def get_consent_by_type(db: Session, user_id: str, consent_type: str) -> Consent | None:
    return db.scalar(
        select(Consent).where(Consent.user_id == user_id, Consent.type == consent_type)
    )
