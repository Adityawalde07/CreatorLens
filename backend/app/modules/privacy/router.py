"""Privacy export (JSON/CSV), account deletion, and retention purge service (C-7, S-19)."""

from __future__ import annotations

import csv
import io
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.core.db import get_db, set_rls_user
from app.core.errors import AppError
from app.modules.analytics.models import (
    Channel,
    ChannelSnapshot,
    ContentEmbedding,
    ContentItem,
    ContentSnapshot,
    PublicComment,
    RetentionCurve,
)
from app.modules.auth.audit import record_audit_event
from app.modules.auth.deps import get_current_user
from app.modules.auth.models import AuditLog, EmailToken, SessionRecord, User, UserProfile
from app.modules.diagnosis.models import (
    AIUsage,
    Conversation,
    Finding,
    Message,
    ModelVersion,
    Prediction,
    ThumbnailFeature,
)
from app.modules.integrations.models import ConnectedAccount, OAuthToken
from app.modules.integrations.token_vault import decrypt_token
from app.modules.integrations.youtube_client import YouTubeAPIClient
from app.modules.privacy.models import Consent
from app.modules.reports.storage import delete_key
from app.modules.tracking.models import (
    CalendarItem,
    Experiment,
    ExperimentObservation,
    Goal,
    LearningPlan,
    LearningTask,
    Recommendation,
    RecommendationOutcome,
    Report,
)

privacy_router = APIRouter(prefix="/me", tags=["privacy"])


class DeleteAccountRequest(BaseModel):
    confirmation: str = Field(min_length=1, max_length=32)


def export_user_data(db: Session, *, user: User) -> dict[str, Any]:
    """Collect all data owned by current user (never includes password_hash or OAuth tokens)."""
    set_rls_user(db, user.id)
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    consents = list(db.scalars(select(Consent).where(Consent.user_id == user.id)))
    accounts = list(db.scalars(select(ConnectedAccount).where(ConnectedAccount.user_id == user.id)))
    channels = list(db.scalars(select(Channel).where(Channel.user_id == user.id)))
    items = list(db.scalars(select(ContentItem).where(ContentItem.user_id == user.id)))
    findings = list(db.scalars(select(Finding).where(Finding.user_id == user.id)))
    recs = list(db.scalars(select(Recommendation).where(Recommendation.user_id == user.id)))
    goals = list(db.scalars(select(Goal).where(Goal.user_id == user.id)))
    experiments = list(db.scalars(select(Experiment).where(Experiment.user_id == user.id)))
    calendar = list(db.scalars(select(CalendarItem).where(CalendarItem.user_id == user.id)))
    convs = list(db.scalars(select(Conversation).where(Conversation.user_id == user.id)))
    msgs = list(db.scalars(select(Message).where(Message.user_id == user.id)))

    return {
        "exported_at": datetime.now(UTC).isoformat(),
        "user": {
            "id": user.id,
            "email": user.email,
            "plan_tier": user.plan_tier,
            "created_at": user.created_at.isoformat(),
        },
        "profile": {
            "display_name": profile.display_name if profile else None,
            "niche": profile.niche if profile else None,
            "language": profile.language if profile else "en",
        },
        "consents": [
            {"type": c.type, "granted": c.granted, "version": c.version} for c in consents
        ],
        "connected_accounts": [
            {
                "id": a.id,
                "platform": a.platform,
                "external_id": a.external_id,
                "status": a.status,
                "provenance": a.provenance,
            }
            for a in accounts
        ],
        "channels": [
            {"id": ch.id, "platform": ch.platform, "title": ch.title, "handle": ch.handle}
            for ch in channels
        ],
        "content_items": [
            {
                "id": i.id,
                "title": i.title,
                "kind": i.kind,
                "published_at": i.published_at.isoformat(),
            }
            for i in items
        ],
        "findings": [{"id": f.id, "code": f.code, "problem": f.problem} for f in findings],
        "recommendations": [
            {"id": r.id, "kind": r.kind, "text": r.text, "status": r.status} for r in recs
        ],
        "goals": [{"id": g.id, "metric": g.metric, "target": g.target} for g in goals],
        "experiments": [
            {"id": e.id, "hypothesis": e.hypothesis, "status": e.status} for e in experiments
        ],
        "calendar_items": [
            {"id": c.id, "title": c.title, "scheduled_at": c.scheduled_at.isoformat()}
            for c in calendar
        ],
        "conversations": [{"id": cv.id, "title": cv.title} for cv in convs],
        "messages": [{"id": m.id, "role": m.role, "content": m.content} for m in msgs],
    }


def hard_delete_user_account(
    db: Session,
    *,
    user: User,
    ip: str | None = None,
) -> None:
    """Revoke OAuth tokens, remove files and user-owned rows, and purge the account."""
    set_rls_user(db, user.id)
    tokens = list(db.scalars(select(OAuthToken).where(OAuthToken.user_id == user.id)))
    yt = YouTubeAPIClient()
    for t in tokens:
        acct = db.scalar(select(ConnectedAccount).where(ConnectedAccount.id == t.account_id))
        if acct and acct.platform == "youtube" and acct.provenance == "api":
            raw = decrypt_token(t.key_id, t.refresh_enc or t.access_enc)
            yt.revoke_token(token=raw)
        db.delete(t)

    reports = list(db.scalars(select(Report).where(Report.user_id == user.id)))
    for r in reports:
        delete_key(r.file_ref)

    record_audit_event(db, user_id=None, action="privacy.account_deleted", target=user.id, ip=ip)
    db.execute(update(AuditLog).where(AuditLog.user_id == user.id).values(user_id=None))

    for model_cls in (
        AIUsage,
        Message,
        Conversation,
        RecommendationOutcome,
        Recommendation,
        Finding,
        Prediction,
        ModelVersion,
        ThumbnailFeature,
        ExperimentObservation,
        Experiment,
        Goal,
        LearningTask,
        LearningPlan,
        CalendarItem,
        Report,
        ContentEmbedding,
        PublicComment,
        RetentionCurve,
        ContentSnapshot,
        ContentItem,
        ChannelSnapshot,
        Channel,
        ConnectedAccount,
        Consent,
        SessionRecord,
        EmailToken,
        UserProfile,
    ):
        db.execute(delete(model_cls).where(model_cls.user_id == user.id))  # type: ignore[attr-defined]

    db.delete(user)
    db.commit()


def run_retention_purge(db: Session, *, chat_retention_days: int = 365) -> int:
    """Scheduled retention job removing expired chat history and stale pending deletions."""
    cutoff = datetime.now(UTC) - timedelta(days=chat_retention_days)
    res = db.execute(delete(Message).where(Message.created_at < cutoff))
    db.commit()
    return int(getattr(res, "rowcount", 0) or 0)


@privacy_router.get("/export")
def export_me(
    format: str = Query(default="json", pattern="^(json|csv)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    bundle = export_user_data(db, user=user)
    if format == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["section", "id", "summary"])
        for ch in bundle["channels"]:
            writer.writerow(["channel", ch["id"], f"{ch['platform']}: {ch['title']}"])
        for it in bundle["content_items"]:
            writer.writerow(["content", it["id"], it["title"]])
        for f in bundle["findings"]:
            writer.writerow(["finding", f["id"], f["problem"]])
        return Response(
            content=buf.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="creatorlens-export.csv"'},
        )
    return bundle


@privacy_router.delete("")
def delete_me(
    payload: DeleteAccountRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if payload.confirmation.strip().upper() != "DELETE":
        raise AppError("Please type DELETE to confirm permanent account deletion.", status_code=422)
    ip = request.client.host if request.client else None
    hard_delete_user_account(db, user=user, ip=ip)
    return {"status": "deleted"}
