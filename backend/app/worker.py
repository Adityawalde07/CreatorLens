"""Celery application and Beat schedule configuration."""

from __future__ import annotations

from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "creatorlens",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "incremental-sync-6h": {
            "task": "app.worker.ping_beat",
            "schedule": crontab(minute=0, hour="*/6"),
        },
        "daily-snapshot-0200": {
            "task": "app.worker.ping_beat",
            "schedule": crontab(minute=0, hour=2),
        },
    },
)


@celery_app.task(name="app.worker.ping_beat")
def ping_beat() -> dict[str, str]:
    """Baseline verification task confirming worker + Redis roundtrip."""
    return {"status": "pong"}
