"""Goals CRUD and 30-day personalized learning plan generator linked to findings (H-4, H-5)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import set_rls_user
from app.core.errors import NotFoundError
from app.modules.analytics.service import get_analytics_overview
from app.modules.diagnosis.models import Finding
from app.modules.diagnosis.service import list_findings_for_user
from app.modules.tracking.models import Goal, LearningPlan, LearningTask


class GoalCreateRequest(BaseModel):
    metric: str = Field(min_length=2, max_length=64)
    target: float = Field(gt=0)
    deadline: datetime | None = None


class GoalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    metric: str
    target: float
    current_value: float
    progress_pct: float = 0.0
    deadline: datetime | None
    status: str
    created_at: datetime


class LearningTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    plan_id: str
    week: int
    task: str
    status: str
    due_at: datetime | None
    linked_finding_id: str | None


class TaskPatchRequest(BaseModel):
    status: str = Field(pattern="^(pending|in_progress|done|skipped)$")


def _goal_to_response(g: Goal, ov: Any) -> GoalResponse:
    cur = g.current_value
    if ov.channel:
        if g.metric == "views":
            cur = float(ov.current.views)
        elif g.metric == "followers":
            cur = float(ov.channel.followers)
        elif g.metric == "engagement_rate":
            cur = round(ov.current.engagement_rate * 100, 2)
    pct = min(100.0, round((cur / g.target) * 100.0, 1)) if g.target > 0 else 0.0
    item = GoalResponse.model_validate(g)
    item.current_value = cur
    item.progress_pct = pct
    return item


def list_goals(db: Session, *, user_id: str) -> list[GoalResponse]:
    set_rls_user(db, user_id)
    ov = get_analytics_overview(db, user_id=user_id, days=28)
    rows = db.scalars(select(Goal).where(Goal.user_id == user_id).order_by(Goal.created_at.desc()))
    return [_goal_to_response(g, ov) for g in rows]


def create_goal(db: Session, *, user_id: str, payload: GoalCreateRequest) -> GoalResponse:
    set_rls_user(db, user_id)
    g = Goal(
        user_id=user_id,
        metric=payload.metric,
        target=payload.target,
        deadline=payload.deadline,
        status="active",
    )
    db.add(g)
    db.commit()
    db.refresh(g)
    ov = get_analytics_overview(db, user_id=user_id, days=28)
    return _goal_to_response(g, ov)


def delete_goal(db: Session, *, user_id: str, goal_id: str) -> None:
    set_rls_user(db, user_id)
    g = db.scalar(select(Goal).where(Goal.id == goal_id, Goal.user_id == user_id))
    if g is None:
        raise NotFoundError("Goal not found.")
    db.delete(g)
    db.commit()


def generate_learning_plan(db: Session, *, user_id: str) -> dict[str, Any]:
    set_rls_user(db, user_id)
    findings_res = list_findings_for_user(db, user_id=user_id)
    findings_rows = list(
        db.scalars(
            select(Finding).where(Finding.user_id == user_id).order_by(Finding.created_at.desc())
        )
    )

    plan = LearningPlan(user_id=user_id, title="30-Day Personalized Creator Plan")
    db.add(plan)
    db.flush()

    now = datetime.now(UTC)
    tasks_spec: list[tuple[int, str, str | None]] = []

    for idx, f in enumerate(findings_res.findings[:3], start=1):
        tasks_spec.append((idx, f"{f.action} (Monitor: {f.monitor_metric})", f.id))

    defaults = [
        (1, "Audit your top 3 past videos and write down what made their openings clear.", None),
        (2, "Batch-prepare 2 titles and thumbnail concepts before filming.", None),
        (3, "Run one small experiment in Experiment Lab and log the start date.", None),
        (4, "Review observed changes in Growth Tracking and export your monthly report.", None),
    ]
    existing_weeks = {w for w, _, _ in tasks_spec}
    for w, txt, fid in defaults:
        if w not in existing_weeks or len(tasks_spec) < 4:
            tasks_spec.append((w, txt, fid or (findings_rows[0].id if findings_rows else None)))

    created_tasks: list[LearningTask] = []
    for week, task_text, fid in sorted(tasks_spec, key=lambda x: x[0])[:6]:
        t = LearningTask(
            user_id=user_id,
            plan_id=plan.id,
            week=week,
            task=task_text,
            status="pending",
            due_at=now + timedelta(days=week * 7),
            linked_finding_id=fid,
        )
        db.add(t)
        created_tasks.append(t)

    db.commit()
    for t in created_tasks:
        db.refresh(t)

    return {
        "plan": {"id": plan.id, "title": plan.title, "created_at": plan.created_at},
        "tasks": [LearningTaskResponse.model_validate(t) for t in created_tasks],
    }


def get_learning_plan(db: Session, *, user_id: str) -> dict[str, Any]:
    set_rls_user(db, user_id)
    plan = db.scalar(
        select(LearningPlan)
        .where(LearningPlan.user_id == user_id)
        .order_by(LearningPlan.created_at.desc())
    )
    if plan is None:
        return generate_learning_plan(db, user_id=user_id)

    tasks = list(
        db.scalars(
            select(LearningTask)
            .where(LearningTask.plan_id == plan.id, LearningTask.user_id == user_id)
            .order_by(LearningTask.week.asc())
        )
    )
    return {
        "plan": {"id": plan.id, "title": plan.title, "created_at": plan.created_at},
        "tasks": [LearningTaskResponse.model_validate(t) for t in tasks],
    }


def update_learning_task(
    db: Session, *, user_id: str, task_id: str, status: str
) -> LearningTaskResponse:
    set_rls_user(db, user_id)
    t = db.scalar(
        select(LearningTask).where(LearningTask.id == task_id, LearningTask.user_id == user_id)
    )
    if t is None:
        raise NotFoundError("Learning task not found.")
    t.status = status
    db.commit()
    db.refresh(t)
    return LearningTaskResponse.model_validate(t)
