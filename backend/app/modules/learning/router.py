"""HTTP routers for /goals and /learning/* endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.modules.auth.deps import get_current_user
from app.modules.auth.models import User
from app.modules.learning import service
from app.modules.learning.service import (
    GoalCreateRequest,
    GoalResponse,
    LearningTaskResponse,
    TaskPatchRequest,
)

goals_router = APIRouter(prefix="/goals", tags=["learning"])
learning_router = APIRouter(prefix="/learning", tags=["learning"])


@goals_router.get("", response_model=list[GoalResponse])
def list_goals(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[GoalResponse]:
    return service.list_goals(db, user_id=user.id)


@goals_router.post("", response_model=GoalResponse)
def create_goal(
    payload: GoalCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GoalResponse:
    return service.create_goal(db, user_id=user.id, payload=payload)


@goals_router.delete("/{goal_id}")
def delete_goal(
    goal_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service.delete_goal(db, user_id=user.id, goal_id=goal_id)
    return {"status": "deleted"}


@learning_router.get("/plan")
def get_plan(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return service.get_learning_plan(db, user_id=user.id)


@learning_router.post("/plan/regenerate")
def regenerate_plan(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return service.generate_learning_plan(db, user_id=user.id)


@learning_router.patch("/tasks/{task_id}", response_model=LearningTaskResponse)
def patch_task(
    task_id: str,
    payload: TaskPatchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningTaskResponse:
    return service.update_learning_task(db, user_id=user.id, task_id=task_id, status=payload.status)
