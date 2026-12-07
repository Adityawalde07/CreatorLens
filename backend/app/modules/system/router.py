"""System health and readiness endpoints."""

from __future__ import annotations

import redis
from fastapi import APIRouter, Response, status
from sqlalchemy import text

from app.core.config import get_settings
from app.core.constants import PRODUCT_NAME
from app.core.db import get_engine

router = APIRouter(tags=["system"])


@router.get("/health", summary="Liveness check")
def health_check() -> dict[str, str]:
    """Return service liveness without touching external dependencies."""
    settings = get_settings()
    return {
        "status": "ok",
        "product": PRODUCT_NAME,
        "env": settings.APP_ENV,
    }


@router.get("/ready", summary="Readiness check")
def readiness_check(response: Response) -> dict[str, object]:
    """Verify database and Redis connectivity."""
    settings = get_settings()
    checks: dict[str, str] = {"database": "error", "redis": "error"}

    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "unavailable"

    try:
        client = redis.Redis.from_url(
            settings.REDIS_URL,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        client.ping()
        client.close()
        checks["redis"] = "ok"
    except Exception:
        checks["redis"] = "unavailable"

    all_ok = all(v == "ok" for v in checks.values())
    if not all_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {
        "status": "ready" if all_ok else "degraded",
        "checks": checks,
    }
