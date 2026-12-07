"""HTTP router for /reports/* endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.modules.auth.deps import get_current_user
from app.modules.auth.models import User
from app.modules.reports import pdf_service

reports_router = APIRouter(prefix="/reports", tags=["reports"])


class ReportGenerateRequest(BaseModel):
    period: str = Field(default="weekly", pattern="^(weekly|monthly)$")


@reports_router.get("")
def list_reports(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    return pdf_service.list_reports(db, user_id=user.id)


@reports_router.post("/generate")
def generate_report(
    payload: ReportGenerateRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return pdf_service.generate_pdf_report(
        db,
        user_id=user.id,
        period=payload.period if payload else "weekly",
    )


@reports_router.get("/{report_id}/download")
def download_report(
    report_id: str,
    exp: int | None = Query(default=None),
    sig: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    pdf_bytes = pdf_service.download_report_bytes(
        db,
        user_id=user.id,
        report_id=report_id,
        exp=exp,
        sig=sig,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="creatorlens-{report_id[:8]}.pdf"'},
    )
