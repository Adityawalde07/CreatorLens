"""HTTP router for /predictions/* and /ml/* endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.modules.auth.deps import get_current_user
from app.modules.auth.models import User
from app.modules.ml import service
from app.modules.ml.schemas import (
    ContentPredictionResponse,
    IdeaPredictionRequest,
    IdeaPredictionResponse,
    ModelVersionResponse,
    TrainModelsResponse,
)

predictions_router = APIRouter(prefix="/predictions", tags=["predictions"])
ml_router = APIRouter(prefix="/ml", tags=["ml"])


@predictions_router.post("/idea", response_model=IdeaPredictionResponse)
def predict_idea(
    payload: IdeaPredictionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IdeaPredictionResponse:
    return service.validate_idea(
        db,
        user_id=user.id,
        title=payload.title,
        description=payload.description,
        kind=payload.kind,
        duration_s=payload.duration_s,
        channel_id=payload.channel_id,
    )


@predictions_router.get("/content/{content_id}", response_model=ContentPredictionResponse)
def predict_content(
    content_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContentPredictionResponse:
    return service.get_content_prediction(db, user_id=user.id, content_id=content_id)


@ml_router.post("/train", response_model=TrainModelsResponse)
def train_models(
    channel_id: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TrainModelsResponse:
    return service.train_user_models(db, user_id=user.id, channel_id=channel_id)


@ml_router.get("/models", response_model=list[ModelVersionResponse])
def list_models(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ModelVersionResponse]:
    return service.list_model_versions(db, user_id=user.id)


@ml_router.get("/forecast/subscribers")
def subscriber_forecast(
    channel_id: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return service.get_subscriber_forecast(db, user_id=user.id, channel_id=channel_id)


@ml_router.get("/clusters")
def topic_clusters(
    channel_id: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return service.get_topic_clusters(db, user_id=user.id, channel_id=channel_id)


@ml_router.get("/anomalies")
def anomalies(
    channel_id: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return service.get_channel_anomalies(db, user_id=user.id, channel_id=channel_id)


@ml_router.get("/monitoring")
def monitoring(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return service.get_prediction_monitoring(db, user_id=user.id)
