"""Public demo endpoints (active only when DEMO_MODE_ENABLED=true)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.core.config import get_settings
from app.core.errors import NotFoundError
from app.modules.ingestion.demo_data import build_public_demo_overview

demo_router = APIRouter(prefix="/demo", tags=["demo"])


@demo_router.get("/overview")
def get_public_demo_overview() -> dict[str, Any]:
    if not get_settings().DEMO_MODE_ENABLED:
        raise NotFoundError("Demo mode is disabled.")
    return build_public_demo_overview()
