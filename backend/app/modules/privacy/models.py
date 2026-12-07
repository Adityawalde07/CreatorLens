"""Privacy consents ORM model."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.types import UUIDStr, new_uuid


def utcnow() -> datetime:
    return datetime.now(UTC)


class Consent(Base):
    __tablename__ = "consents"
    __table_args__ = (Index("ix_consents_user_type", "user_id", "type"),)

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    type: Mapped[str] = mapped_column(String(64), nullable=False)
    granted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    version: Mapped[str] = mapped_column(String(32), default="v1.0", nullable=False)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
