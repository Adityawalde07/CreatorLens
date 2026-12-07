"""HTTP routers for /integrations/* and /uploads/csv."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.modules.auth.deps import get_current_user, get_verified_user
from app.modules.auth.models import User
from app.modules.ingestion.csv_importer import import_csv_analytics
from app.modules.ingestion.sync import sync_connected_account
from app.modules.integrations import service
from app.modules.integrations.availability import METRIC_AVAILABILITY
from app.modules.integrations.schemas import (
    AvailabilityResponse,
    ConnectStartResponse,
    CSVUploadResponse,
    DisconnectResponse,
    IntegrationsOverviewResponse,
    SyncResponse,
)

integrations_router = APIRouter(prefix="/integrations", tags=["integrations"])
uploads_router = APIRouter(prefix="/uploads", tags=["uploads"])


@integrations_router.get("", response_model=IntegrationsOverviewResponse)
def list_integrations(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IntegrationsOverviewResponse:
    settings = get_settings()
    accounts = service.list_user_integrations(db, user.id)
    return IntegrationsOverviewResponse(
        mode=settings.INTEGRATIONS_MODE,
        feature_instagram=settings.FEATURE_INSTAGRAM,
        accounts=accounts,
    )


@integrations_router.get("/availability", response_model=AvailabilityResponse)
def metric_availability() -> AvailabilityResponse:
    return AvailabilityResponse(platforms=METRIC_AVAILABILITY)


@integrations_router.get("/{platform}/connect", response_model=ConnectStartResponse)
def connect_platform(
    platform: str,
    user: User = Depends(get_verified_user),
) -> ConnectStartResponse:
    res = service.start_connect_flow(user_id=user.id, platform=platform)
    return ConnectStartResponse(**res)


@integrations_router.get("/{platform}/callback", response_model=SyncResponse)
def platform_callback(
    platform: str,
    code: str = Query(...),
    state: str = Query(...),
    request: Request = None,  # type: ignore[assignment]
    user: User = Depends(get_verified_user),
    db: Session = Depends(get_db),
) -> SyncResponse:
    ip = request.client.host if request and request.client else None
    res = service.complete_connect_callback(
        db,
        user_id=user.id,
        platform=platform,
        code=code,
        state=state,
        ip=ip,
    )
    return SyncResponse(**res)  # type: ignore[arg-type]


@integrations_router.post("/{account_id}/sync", response_model=SyncResponse)
def sync_account(
    account_id: str,
    request: Request,
    user: User = Depends(get_verified_user),
    db: Session = Depends(get_db),
) -> SyncResponse:
    ip = request.client.host if request.client else None
    account = service.get_user_account(db, user_id=user.id, account_id=account_id)
    res = sync_connected_account(db, account=account, ip=ip)
    return SyncResponse(**res)  # type: ignore[arg-type]


@integrations_router.delete("/{account_id}", response_model=DisconnectResponse)
def disconnect_integration(
    account_id: str,
    request: Request,
    delete_data: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DisconnectResponse:
    ip = request.client.host if request.client else None
    res = service.disconnect_account(
        db,
        user_id=user.id,
        account_id=account_id,
        delete_data=delete_data,
        ip=ip,
    )
    return DisconnectResponse(**res)  # type: ignore[arg-type]


@uploads_router.post("/csv", response_model=CSVUploadResponse)
async def upload_csv(
    request: Request,
    platform: str = Form(default="youtube"),
    channel_title: str | None = Form(default=None),
    file: UploadFile = File(...),
    user: User = Depends(get_verified_user),
    db: Session = Depends(get_db),
) -> CSVUploadResponse:
    raw_bytes = await file.read()
    ip = request.client.host if request.client else None
    res = import_csv_analytics(
        db,
        user_id=user.id,
        platform=platform,
        filename=file.filename or "upload.csv",
        raw_bytes=raw_bytes,
        channel_title=channel_title,
        ip=ip,
    )
    return CSVUploadResponse(**res)  # type: ignore[arg-type]
