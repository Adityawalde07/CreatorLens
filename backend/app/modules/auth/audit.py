"""Audit logging service for sensitive security and privacy events."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.logging import scrub_sensitive_data
from app.core.security import hash_ip
from app.modules.auth.models import AuditLog


def record_audit_event(
    db: Session,
    *,
    user_id: str | None,
    action: str,
    target: str | None = None,
    ip: str | None = None,
    meta: dict[str, Any] | None = None,
) -> AuditLog:
    """Persist a scrubbed audit log record."""
    safe_meta = scrub_sensitive_data(meta) if meta else None
    entry = AuditLog(
        user_id=user_id,
        action=action,
        target=target,
        ip_hash=hash_ip(ip),
        meta=safe_meta,
    )
    db.add(entry)
    db.flush()
    return entry
