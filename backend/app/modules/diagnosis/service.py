"""Diagnosis findings persistence and refresh service (E-8)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import set_rls_user
from app.core.errors import NotFoundError
from app.modules.analytics.models import Channel, ContentItem, RetentionCurve
from app.modules.analytics.service import (
    _select_user_channel,
    analyze_retention_bins,
    get_channel_content_items,
)
from app.modules.diagnosis.engine import compute_health_score, detect_findings
from app.modules.diagnosis.models import Finding
from app.modules.diagnosis.schemas import (
    FindingResponse,
    FindingsListResponse,
)


def refresh_findings_for_user(
    db: Session,
    *,
    user_id: str,
    channel_id: str | None = None,
    platform: str | None = None,
) -> FindingsListResponse:
    set_rls_user(db, user_id)
    ch: Channel | None = _select_user_channel(
        db, user_id=user_id, channel_id=channel_id, platform=platform
    )
    if ch is None:
        return FindingsListResponse(
            health_score=compute_health_score([], is_demo=False),
            findings=[],
            is_demo=False,
        )

    items = get_channel_content_items(db, user_id=user_id, channel_id=ch.id)

    # Check latest retention curve drop-off if available
    drop_pct: int | None = None
    if items:
        latest_curve = db.scalar(
            select(RetentionCurve)
            .join(ContentItem, RetentionCurve.content_id == ContentItem.id)
            .where(ContentItem.channel_id == ch.id, RetentionCurve.user_id == user_id)
            .order_by(RetentionCurve.captured_at.desc())
        )
        if latest_curve and latest_curve.bins:
            drop_pct, _ = analyze_retention_bins(latest_curve.bins)

    diagnosed = detect_findings(items, retention_drop_pct=drop_pct)
    existing_rows = list(
        db.scalars(select(Finding).where(Finding.user_id == user_id, Finding.channel_id == ch.id))
    )
    existing_by_code = {row.code: row for row in existing_rows}

    active_codes = {f.code for f in diagnosed}
    for row in existing_rows:
        if row.code not in active_codes and row.status == "open":
            row.status = "resolved"

    for df in diagnosed:
        existing_row = existing_by_code.get(df.code)
        if existing_row is None:
            db.add(
                Finding(
                    user_id=user_id,
                    channel_id=ch.id,
                    code=df.code,
                    problem=df.problem,
                    evidence=df.evidence,
                    possible_cause=df.possible_cause,
                    confidence=df.confidence,
                    action=df.action,
                    monitor_metric=df.monitor_metric,
                    status="open",
                    provenance=ch.provenance,
                )
            )
        else:
            existing_row.problem = df.problem
            existing_row.evidence = df.evidence
            existing_row.possible_cause = df.possible_cause
            existing_row.confidence = df.confidence
            existing_row.action = df.action
            existing_row.monitor_metric = df.monitor_metric

    db.commit()
    return list_findings_for_user(db, user_id=user_id, channel_id=ch.id)


def list_findings_for_user(
    db: Session,
    *,
    user_id: str,
    channel_id: str | None = None,
    platform: str | None = None,
) -> FindingsListResponse:
    set_rls_user(db, user_id)
    ch = _select_user_channel(db, user_id=user_id, channel_id=channel_id, platform=platform)
    if ch is None:
        return FindingsListResponse(
            health_score=compute_health_score([], is_demo=False),
            findings=[],
            is_demo=False,
        )

    items = get_channel_content_items(db, user_id=user_id, channel_id=ch.id)
    rows = list(
        db.scalars(
            select(Finding)
            .where(Finding.user_id == user_id, Finding.channel_id == ch.id)
            .order_by(Finding.created_at.desc())
        )
    )
    if not rows and items:
        return refresh_findings_for_user(db, user_id=user_id, channel_id=ch.id)

    health = compute_health_score(items, is_demo=(ch.provenance == "demo"))
    return FindingsListResponse(
        health_score=health,
        findings=[FindingResponse.model_validate(r) for r in rows],
        is_demo=(ch.provenance == "demo"),
    )


def get_finding_for_user(db: Session, *, user_id: str, finding_id: str) -> FindingResponse:
    set_rls_user(db, user_id)
    row = db.scalar(select(Finding).where(Finding.id == finding_id, Finding.user_id == user_id))
    if row is None:
        raise NotFoundError("Finding not found.")
    return FindingResponse.model_validate(row)


def update_finding_status(
    db: Session, *, user_id: str, finding_id: str, status: str
) -> FindingResponse:
    set_rls_user(db, user_id)
    row = db.scalar(select(Finding).where(Finding.id == finding_id, Finding.user_id == user_id))
    if row is None:
        raise NotFoundError("Finding not found.")
    row.status = status
    db.commit()
    db.refresh(row)
    return FindingResponse.model_validate(row)
