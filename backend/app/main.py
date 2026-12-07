"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.constants import API_PREFIX, PRODUCT_NAME
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.security import SecurityHeadersMiddleware
from app.modules.analytics.router import analytics_router
from app.modules.assistant.router import assistant_router
from app.modules.auth.google_signin import google_auth_router
from app.modules.auth.router import auth_router, me_router
from app.modules.benchmarking.router import benchmarks_router
from app.modules.diagnosis.router import findings_router
from app.modules.experiments.router import experiments_router
from app.modules.genai.router import genai_rec_router, genai_router
from app.modules.integrations.router import integrations_router, uploads_router
from app.modules.learning.router import goals_router, learning_router
from app.modules.ml.router import ml_router, predictions_router
from app.modules.privacy.router import privacy_router
from app.modules.reports.calendar_router import calendar_router
from app.modules.reports.charts_router import charts_router
from app.modules.reports.reports_router import reports_router
from app.modules.system.demo_router import demo_router
from app.modules.system.router import router as system_router
from app.modules.tracking.router import tracking_router
from app.modules.vision.service import vision_router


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

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    # System routes at /api/v1/* and root
    app.include_router(system_router, prefix=API_PREFIX)
    app.include_router(system_router)

    # Feature module routers under /api/v1
    app.include_router(auth_router, prefix=API_PREFIX)
    app.include_router(google_auth_router, prefix=API_PREFIX)
    app.include_router(me_router, prefix=API_PREFIX)
    app.include_router(privacy_router, prefix=API_PREFIX)
    app.include_router(integrations_router, prefix=API_PREFIX)
    app.include_router(uploads_router, prefix=API_PREFIX)
    app.include_router(analytics_router, prefix=API_PREFIX)
    app.include_router(findings_router, prefix=API_PREFIX)
    app.include_router(predictions_router, prefix=API_PREFIX)
    app.include_router(ml_router, prefix=API_PREFIX)
    app.include_router(assistant_router, prefix=API_PREFIX)
    app.include_router(genai_rec_router, prefix=API_PREFIX)
    app.include_router(tracking_router, prefix=API_PREFIX)
    app.include_router(goals_router, prefix=API_PREFIX)
    app.include_router(learning_router, prefix=API_PREFIX)
    app.include_router(experiments_router, prefix=API_PREFIX)
    app.include_router(benchmarks_router, prefix=API_PREFIX)
    app.include_router(calendar_router, prefix=API_PREFIX)
    app.include_router(reports_router, prefix=API_PREFIX)
    app.include_router(vision_router, prefix=API_PREFIX)
    app.include_router(genai_router, prefix=API_PREFIX)
    app.include_router(charts_router, prefix=API_PREFIX)
    app.include_router(demo_router, prefix=API_PREFIX)

    return app


app = create_app()
