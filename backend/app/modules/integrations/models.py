"""Platform integrations and encrypted OAuth token vault ORM models."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.types import JSONBType, UUIDStr, new_uuid


def utcnow() -> datetime:
    return datetime.now(UTC)


class ConnectedAccount(Base):
    __tablename__ = "connected_accounts"
    __table_args__ = (Index("ix_connected_accounts_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    external_id: Mapped[str] = mapped_column(String(128), nullable=False)
    scopes: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    provenance: Mapped[str] = mapped_column(String(32), default="api", nullable=False)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class OAuthToken(Base):
    __tablename__ = "oauth_tokens"

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    account_id: Mapped[str] = mapped_column(
        UUIDStr(),
        ForeignKey("connected_accounts.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    access_enc: Mapped[str] = mapped_column(Text, nullable=False)
    refresh_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    key_id: Mapped[str] = mapped_column(String(32), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
