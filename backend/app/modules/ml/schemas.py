"""Pydantic schemas for ML predictions, training, clusters, anomalies, and monitoring."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class IdeaPredictionRequest(BaseModel):
    title: str = Field(min_length=2, max_length=300)
    description: str = Field(default="", max_length=2000)
    kind: str = Field(default="video", pattern="^(video|short|reel|post)$")
    duration_s: int = Field(default=480, ge=5, le=14400)
    channel_id: str | None = None


class SimilarVideoItem(BaseModel):
    content_id: str
    title: str
    views: int
    similarity: float


class IdeaPredictionResponse(BaseModel):
    status: str
    reason: str
    low: float | None = None
    mid: float | None = None
    high: float | None = None
    provenance_used: str | None = None
    similar_past_videos: list[SimilarVideoItem] = []
    caveat: str


class ContentPredictionResponse(BaseModel):
    content_id: str
    status: str
    reason: str
    low: float | None = None
    mid: float | None = None
    high: float | None = None
    actual: int | None = None
    outlier_kind: str | None = None
    feature_attributions: list[dict[str, Any]] = []


class ModelVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    version: str
    provenance: str
    metrics: dict[str, Any]
    data_window: str
    card_path: str
    active: bool
    created_at: datetime


class TrainModelsResponse(BaseModel):
    trained: list[ModelVersionResponse]
    skipped: list[str]
