"""HTTP router for /experiments endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.modules.auth.deps import get_current_user
from app.modules.auth.models import User
from app.modules.experiments import service
from app.modules.experiments.service import (
    ExperimentCloseRequest,
    ExperimentCreateRequest,
    ExperimentResponse,
)

experiments_router = APIRouter(prefix="/experiments", tags=["experiments"])


@experiments_router.get("", response_model=list[ExperimentResponse])
def list_experiments(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ExperimentResponse]:
    return service.list_experiments(db, user_id=user.id)


@experiments_router.post("", response_model=ExperimentResponse)
def create_experiment(
    payload: ExperimentCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExperimentResponse:
    return service.create_experiment(db, user_id=user.id, payload=payload)


@experiments_router.get("/{experiment_id}", response_model=ExperimentResponse)
def get_experiment(
    experiment_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExperimentResponse:
    return service.get_experiment(db, user_id=user.id, experiment_id=experiment_id)


@experiments_router.post("/{experiment_id}/close", response_model=ExperimentResponse)
def close_experiment(
    experiment_id: str,
    payload: ExperimentCloseRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExperimentResponse:
    return service.close_experiment(
        db,
        user_id=user.id,
        experiment_id=experiment_id,
        payload=payload or ExperimentCloseRequest(),
    )
