"""Growth system ORM models: recommendations, goals, learning, experiments, calendar, reports."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.types import JSONBType, UUIDStr, new_uuid


def utcnow() -> datetime:
    return datetime.now(UTC)


class Recommendation(Base):
    __tablename__ = "recommendations"
    __table_args__ = (Index("ix_recommendations_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    finding_id: Mapped[str | None] = mapped_column(
        UUIDStr(), ForeignKey("findings.id", ondelete="SET NULL"), nullable=True
    )
    channel_id: Mapped[str | None] = mapped_column(
        UUIDStr(), ForeignKey("channels.id", ondelete="SET NULL"), nullable=True
    )
    kind: Mapped[str] = mapped_column(String(64), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    why: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="new", nullable=False)
    baseline: Mapped[dict[str, Any] | None] = mapped_column(JSONBType, nullable=True)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class RecommendationOutcome(Base):
    __tablename__ = "recommendation_outcomes"

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recommendation_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("recommendations.id", ondelete="CASCADE"), nullable=False
    )
    window_days: Mapped[int] = mapped_column(Integer, default=14, nullable=False)
    after: Mapped[dict[str, Any]] = mapped_column(JSONBType, default=dict, nullable=False)
    delta: Mapped[dict[str, Any]] = mapped_column(JSONBType, default=dict, nullable=False)
    method: Mapped[str] = mapped_column(String(64), default="diff_in_diff", nullable=False)
    caveat: Mapped[str] = mapped_column(Text, nullable=False)
    measured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class Goal(Base):
    __tablename__ = "goals"
    __table_args__ = (Index("ix_goals_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    metric: Mapped[str] = mapped_column(String(64), nullable=False)
    target: Mapped[float] = mapped_column(Float, nullable=False)
    current_value: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class LearningPlan(Base):
    __tablename__ = "learning_plans"

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), default="30-Day Creator Plan", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class LearningTask(Base):
    __tablename__ = "learning_tasks"
    __table_args__ = (Index("ix_learning_tasks_plan_week", "plan_id", "week"),)

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    plan_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("learning_plans.id", ondelete="CASCADE"), nullable=False
    )
    week: Mapped[int] = mapped_column(Integer, nullable=False)
    task: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    linked_finding_id: Mapped[str | None] = mapped_column(
        UUIDStr(), ForeignKey("findings.id", ondelete="SET NULL"), nullable=True
    )


class Experiment(Base):
    __tablename__ = "experiments"
    __table_args__ = (Index("ix_experiments_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    channel_id: Mapped[str | None] = mapped_column(
        UUIDStr(), ForeignKey("channels.id", ondelete="SET NULL"), nullable=True
    )
    hypothesis: Mapped[str] = mapped_column(Text, nullable=False)
    change: Mapped[str] = mapped_column(Text, nullable=False)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    control_set: Mapped[list[str] | None] = mapped_column(JSONBType, nullable=True)
    before: Mapped[dict[str, Any] | None] = mapped_column(JSONBType, nullable=True)
    after: Mapped[dict[str, Any] | None] = mapped_column(JSONBType, nullable=True)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONBType, nullable=True)
    caveat: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class ExperimentObservation(Base):
    __tablename__ = "experiment_observations"

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    experiment_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False
    )
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    metrics: Mapped[dict[str, Any]] = mapped_column(JSONBType, default=dict, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class CalendarItem(Base):
    __tablename__ = "calendar_items"
    __table_args__ = (Index("ix_calendar_items_user_scheduled", "user_id", "scheduled_at"),)

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    channel_id: Mapped[str | None] = mapped_column(
        UUIDStr(), ForeignKey("channels.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    platform: Mapped[str] = mapped_column(String(32), default="youtube", nullable=False)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="planned", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (Index("ix_reports_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        UUIDStr(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    period: Mapped[str] = mapped_column(String(32), nullable=False)
    file_ref: Mapped[str] = mapped_column(String(512), nullable=False)
    summary: Mapped[dict[str, Any]] = mapped_column(JSONBType, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class BenchmarkGroup(Base):
    __tablename__ = "benchmark_groups"

    id: Mapped[str] = mapped_column(UUIDStr(), primary_key=True, default=new_uuid)
    niche: Mapped[str] = mapped_column(String(120), nullable=False)
    size_band: Mapped[str] = mapped_column(String(64), nullable=False)
    method: Mapped[str] = mapped_column(Text, nullable=False)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSONBType, default=dict, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
