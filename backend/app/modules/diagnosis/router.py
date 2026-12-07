"""HTTP router for /findings endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.modules.auth.deps import get_current_user
from app.modules.auth.models import User
from app.modules.diagnosis import service
from app.modules.diagnosis.schemas import (
    FindingResponse,
    FindingsListResponse,
    FindingStatusUpdate,
)

findings_router = APIRouter(prefix="/findings", tags=["findings"])


@findings_router.get("", response_model=FindingsListResponse)
def list_findings(
    channel_id: str | None = Query(default=None),
    platform: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FindingsListResponse:
    return service.list_findings_for_user(
        db, user_id=user.id, channel_id=channel_id, platform=platform
    )


@findings_router.post("/refresh", response_model=FindingsListResponse)
def refresh_findings(
    channel_id: str | None = Query(default=None),
    platform: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FindingsListResponse:
    return service.refresh_findings_for_user(
        db, user_id=user.id, channel_id=channel_id, platform=platform
    )


@findings_router.get("/{finding_id}", response_model=FindingResponse)
def get_finding(
    finding_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FindingResponse:
    return service.get_finding_for_user(db, user_id=user.id, finding_id=finding_id)


@findings_router.patch("/{finding_id}", response_model=FindingResponse)
def patch_finding(
    finding_id: str,
    payload: FindingStatusUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FindingResponse:
    return service.update_finding_status(
        db, user_id=user.id, finding_id=finding_id, status=payload.status
    )
