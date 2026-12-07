"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.constants import API_PREFIX, PRODUCT_NAME
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.modules.system.router import router as system_router


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)

    app = FastAPI(
        title=f"{PRODUCT_NAME} API",
        version="1.0.0",
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    # Expose system health endpoints both at /api/v1/* (per architecture.md) and root
    app.include_router(system_router, prefix=API_PREFIX)
    app.include_router(system_router)

    return app


app = create_app()
