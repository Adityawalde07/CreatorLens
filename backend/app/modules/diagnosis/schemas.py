"""Pydantic schemas for diagnosis findings and transparent health score."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class HealthComponent(BaseModel):
    name: str
    score: int
    max_score: int
    summary: str


class HealthScoreBreakdown(BaseModel):
    total_score: int
    label: str
    how_is_this_calculated: str
    components: list[HealthComponent]
    is_demo: bool = False


class FindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    channel_id: str
    code: str
    problem: str
    evidence: dict[str, Any]
    possible_cause: str
    confidence: str
    action: str
    monitor_metric: str
    status: str
    provenance: str
    created_at: datetime


class FindingsListResponse(BaseModel):
    health_score: HealthScoreBreakdown
    findings: list[FindingResponse]
    is_demo: bool


class FindingStatusUpdate(BaseModel):
    status: str = Field(pattern="^(open|acknowledged|resolved)$")
