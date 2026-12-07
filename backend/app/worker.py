"""Celery application and Beat schedule configuration."""

from __future__ import annotations

from datetime import UTC, datetime

from celery import Celery
from celery.schedules import crontab
from sqlalchemy import select

from app.core.config import get_settings
from app.core.db import get_session_factory
from app.modules.analytics.models import Channel, ChannelSnapshot
from app.modules.ingestion.sync import sync_connected_account
from app.modules.integrations.models import ConnectedAccount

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
            "task": "app.worker.incremental_sync_all",
            "schedule": crontab(minute=0, hour="*/6"),
        },
        "daily-snapshot-0200": {
            "task": "app.worker.daily_snapshot_all",
            "schedule": crontab(minute=0, hour=2),
        },
        "train-models-weekly": {
            "task": "app.worker.train_models_weekly",
            "schedule": crontab(minute=0, hour=3, day_of_week="sun"),
        },
        "measure-outcomes-daily": {
            "task": "app.worker.measure_outcomes_daily",
            "schedule": crontab(minute=30, hour=3),
        },
        "retention-purge-daily": {
            "task": "app.worker.retention_purge_daily",
            "schedule": crontab(minute=0, hour=4),
        },
    },
)


@celery_app.task(name="app.worker.ping_beat")
def ping_beat() -> dict[str, str]:
    """Baseline verification task confirming worker + Redis roundtrip."""
    return {"status": "pong"}


@celery_app.task(name="app.worker.incremental_sync_all")
def incremental_sync_all() -> dict[str, int]:
    """Sync all active connected accounts incrementally."""
    db = get_session_factory()()
    synced = 0
    failed = 0
    try:
        accounts = list(
            db.scalars(select(ConnectedAccount).where(ConnectedAccount.status == "active"))
        )
        for account in accounts:
            try:
                sync_connected_account(db, account=account)
                synced += 1
            except Exception:
                failed += 1
    finally:
        db.close()
    return {"synced": synced, "failed": failed}


@celery_app.task(name="app.worker.daily_snapshot_all")
def daily_snapshot_all() -> dict[str, int]:
    """Write daily append-only snapshots for active channels."""
    db = get_session_factory()()
    written = 0
    now = datetime.now(UTC)
    try:
        channels = list(db.scalars(select(Channel)))
        for ch in channels:
            last = db.scalar(
                select(ChannelSnapshot)
                .where(ChannelSnapshot.channel_id == ch.id)
                .order_by(ChannelSnapshot.captured_at.desc())
            )
            if (
                last is not None
                and (now - last.captured_at.replace(tzinfo=UTC)).total_seconds() < 72000
            ):
                continue
            db.add(
                ChannelSnapshot(
                    user_id=ch.user_id,
                    channel_id=ch.id,
                    captured_at=now,
                    followers=last.followers if last else 0,
                    total_views=last.total_views if last else 0,
                    metrics={"daily_rollover": True},
                    provenance=ch.provenance,
                )
            )
            written += 1
        db.commit()
    finally:
        db.close()
    return {"snapshots_written": written}


@celery_app.task(name="app.worker.train_models_weekly")
def train_models_weekly() -> dict[str, int]:
    """Weekly model training + evaluation gate job."""
    from app.modules.auth.models import User
    from app.modules.ml.service import train_user_models

    db = get_session_factory()()
    trained = 0
    try:
        for u in db.scalars(select(User).where(User.status == "active")):
            res = train_user_models(db, user_id=u.id)
            trained += len(res.trained)
    finally:
        db.close()
    return {"models_trained": trained}


@celery_app.task(name="app.worker.measure_outcomes_daily")
def measure_outcomes_daily() -> dict[str, int]:
    """Daily check for measuring recommendations whose window has ended."""
    from app.modules.tracking.models import Recommendation
    from app.modules.tracking.outcomes import measure_recommendation_outcome

    db = get_session_factory()()
    measured = 0
    try:
        recs = list(db.scalars(select(Recommendation).where(Recommendation.status == "measuring")))
        for r in recs:
            res = measure_recommendation_outcome(db, user_id=r.user_id, recommendation_id=r.id)
            if res.get("status") == "result":
                measured += 1
    finally:
        db.close()
    return {"outcomes_measured": measured}


@celery_app.task(name="app.worker.retention_purge_daily")
def retention_purge_daily() -> dict[str, int]:
    """Daily retention policy purge."""
    from app.modules.privacy.router import run_retention_purge

    db = get_session_factory()()
    try:
        purged = run_retention_purge(db)
    finally:
        db.close()
    return {"messages_purged": purged}
