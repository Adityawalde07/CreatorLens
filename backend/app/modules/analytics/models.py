"""Channel, content item, and append-only snapshot ORM models."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.types import EmbeddingVectorType, FloatArrayType, JSONBType, UUIDStr, new_uuid


def utcnow() -> datetime:
    return datetime.now(UTC)


class Channel(Base):
    __tablename__ = "channels"
    __table_args__ = (Index("ix_channels_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    account_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("connected_accounts.id", ondelete="CASCADE"), nullable=False
    )
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    external_id: Mapped[str] = mapped_column(String(128), nullable=False)
    handle: Mapped[str] = mapped_column(String(128), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    provenance: Mapped[str] = mapped_column(String(32), default="api", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class ContentItem(Base):
    __tablename__ = "content_items"
    __table_args__ = (
        Index("ix_content_items_channel_published", "channel_id", "published_at"),
        Index("ix_content_items_user_created", "user_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    channel_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("channels.id", ondelete="CASCADE"), nullable=False, index=True
    )
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    external_id: Mapped[str] = mapped_column(String(128), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), default="video", nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_s: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    thumbnail_ref: Mapped[str | None] = mapped_column(String(512), nullable=True)
    provenance: Mapped[str] = mapped_column(String(32), default="api", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class ChannelSnapshot(Base):
    __tablename__ = "channel_snapshots"
    __table_args__ = (Index("ix_channel_snapshots_channel_captured", "channel_id", "captured_at"),)

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    channel_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("channels.id", ondelete="CASCADE"), nullable=False
    )
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    followers: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_views: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSONBType, default=dict, nullable=False)
    provenance: Mapped[str] = mapped_column(String(32), default="api", nullable=False)


class ContentSnapshot(Base):
    __tablename__ = "content_snapshots"
    __table_args__ = (Index("ix_content_snapshots_content_captured", "content_id", "captured_at"),)

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    content_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False
    )
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    views: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    likes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    comments: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    shares: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    saves: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    impressions: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ctr: Mapped[float | None] = mapped_column(Float, nullable=True)
    avg_view_duration: Mapped[float | None] = mapped_column(Float, nullable=True)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSONBType, default=dict, nullable=False)
    provenance: Mapped[str] = mapped_column(String(32), default="api", nullable=False)


class RetentionCurve(Base):
    __tablename__ = "retention_curves"
    __table_args__ = (Index("ix_retention_curves_content_captured", "content_id", "captured_at"),)

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    content_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False
    )
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    bins: Mapped[list[float]] = mapped_column(FloatArrayType, nullable=False)
    provenance: Mapped[str] = mapped_column(String(32), default="api", nullable=False)


class ContentEmbedding(Base):
    __tablename__ = "content_embeddings"

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    content_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("content_items.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    embedding: Mapped[list[float]] = mapped_column(EmbeddingVectorType, nullable=False)
    model: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class PublicComment(Base):
    __tablename__ = "public_comments"
    __table_args__ = (Index("ix_public_comments_content", "content_id", "published_at"),)

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    content_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False
    )
    author_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(EmbeddingVectorType, nullable=True)
    provenance: Mapped[str] = mapped_column(String(32), default="api", nullable=False)
