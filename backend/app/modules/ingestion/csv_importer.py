"""CSV export importer with schema validation for YouTube and Instagram (C-6, S-11)."""

from __future__ import annotations

import csv
import io
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import set_rls_user
from app.core.errors import AppError
from app.modules.analytics.models import Channel, ContentItem, ContentSnapshot
from app.modules.auth.audit import record_audit_event
from app.modules.integrations.models import ConnectedAccount

MAX_CSV_BYTES = 5 * 1024 * 1024

_REQUIRED_COLUMNS: dict[str, set[str]] = {
    "youtube": {"title", "published_at", "views"},
    "instagram": {"title", "published_at", "views"},
}


def _sanitize_cell(val: str) -> str:
    """Strip dangerous leading formula characters to prevent CSV injection on re-export."""
    stripped = val.strip()
    if stripped.startswith(("=", "+", "-", "@")):
        return "'" + stripped
    return stripped


def _parse_int(val: str | None, default: int = 0) -> int:
    if not val or not val.strip():
        return default
    return max(0, int(float(val.strip().replace(",", ""))))


def _parse_optional_float(val: str | None) -> float | None:
    if not val or not val.strip():
        return None
    raw = val.strip().rstrip("%")
    num = float(raw)
    if "%" in val and num > 1.0:
        num = num / 100.0
    return num


def _parse_dt(val: str) -> datetime:
    raw = val.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(raw, fmt)
            return dt.replace(tzinfo=UTC)
        except ValueError:
            continue
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    except ValueError as exc:
        raise AppError(f"Invalid published_at date format: {raw}", status_code=422) from exc


def import_csv_analytics(
    db: Session,
    *,
    user_id: str,
    platform: str,
    filename: str,
    raw_bytes: bytes,
    channel_title: str | None = None,
    ip: str | None = None,
) -> dict[str, object]:
    """Validate and import creator analytics from a CSV export (provenance='csv')."""
    if platform not in _REQUIRED_COLUMNS:
        raise AppError("Platform must be 'youtube' or 'instagram'.", status_code=422)
    if not filename.lower().endswith(".csv"):
        raise AppError("Only .csv files are accepted.", status_code=422, error_code="invalid_file")
    if len(raw_bytes) == 0 or len(raw_bytes) > MAX_CSV_BYTES:
        raise AppError(
            "CSV file must be between 1 byte and 5 MB.",
            status_code=422,
            error_code="invalid_file_size",
        )

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise AppError("CSV file must be valid UTF-8 text.", status_code=422) from exc

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise AppError("CSV file has no header row.", status_code=422)

    headers = {h.strip().lower(): h for h in reader.fieldnames if h}
    missing = _REQUIRED_COLUMNS[platform] - set(headers.keys())
    if missing:
        raise AppError(
            f"CSV missing required columns: {', '.join(sorted(missing))}",
            status_code=422,
            error_code="invalid_csv_schema",
        )

    set_rls_user(db, user_id)
    now = datetime.now(UTC)

    account = db.scalar(
        select(ConnectedAccount).where(
            ConnectedAccount.user_id == user_id,
            ConnectedAccount.platform == platform,
            ConnectedAccount.provenance == "csv",
        )
    )
    if account is None:
        account = ConnectedAccount(
            user_id=user_id,
            platform=platform,
            external_id=f"csv_{platform}_{user_id[:8]}",
            scopes=["csv:upload"],
            status="active",
            provenance="csv",
            last_synced_at=now,
        )
        db.add(account)
        db.flush()
    else:
        account.last_synced_at = now

    channel = db.scalar(
        select(Channel).where(
            Channel.user_id == user_id,
            Channel.account_id == account.id,
        )
    )
    if channel is None:
        channel = Channel(
            user_id=user_id,
            account_id=account.id,
            platform=platform,
            external_id=account.external_id,
            handle=f"@csv_{platform}",
            title=channel_title or f"{platform.title()} CSV Import",
            provenance="csv",
        )
        db.add(channel)
        db.flush()

    imported = 0
    for idx, row in enumerate(reader, start=1):
        norm = {k.strip().lower(): (v or "") for k, v in row.items() if k}
        title = _sanitize_cell(norm.get("title", ""))
        if not title:
            raise AppError(f"Row {idx}: title cannot be empty.", status_code=422)
        pub_at = _parse_dt(norm["published_at"])
        views = _parse_int(norm.get("views"))
        likes = _parse_int(norm.get("likes"))
        comments = _parse_int(norm.get("comments"))
        shares = _parse_int(norm.get("shares"))
        saves = _parse_int(norm.get("saves"))
        impressions_val = norm.get("impressions")
        impressions = _parse_int(impressions_val) if impressions_val else None
        ctr = _parse_optional_float(norm.get("ctr"))
        avg_dur = _parse_optional_float(norm.get("avg_view_duration"))
        duration_s = _parse_int(norm.get("duration_s"), default=300)
        kind = (
            (norm.get("kind") or ("reel" if platform == "instagram" else "video")).strip().lower()
        )
        ext_id = (
            norm.get("external_id") or f"csv_{platform}_{idx}_{int(pub_at.timestamp())}"
        ).strip()

        item = db.scalar(
            select(ContentItem).where(
                ContentItem.channel_id == channel.id,
                ContentItem.external_id == ext_id,
            )
        )
        if item is None:
            item = ContentItem(
                user_id=user_id,
                channel_id=channel.id,
                platform=platform,
                external_id=ext_id,
                kind=kind,
                title=title[:500],
                description=_sanitize_cell(norm.get("description", "")),
                published_at=pub_at,
                duration_s=duration_s,
                tags=[],
                provenance="csv",
            )
            db.add(item)
            db.flush()

        db.add(
            ContentSnapshot(
                user_id=user_id,
                content_id=item.id,
                captured_at=now,
                views=views,
                likes=likes,
                comments=comments,
                shares=shares,
                saves=saves,
                impressions=impressions,
                ctr=ctr,
                avg_view_duration=avg_dur,
                metrics={"source": "csv"},
                provenance="csv",
            )
        )
        imported += 1

    record_audit_event(
        db,
        user_id=user_id,
        action="ingestion.csv_imported",
        target=channel.id,
        ip=ip,
        meta={"platform": platform, "rows": imported},
    )
    db.commit()
    return {
        "channel_id": channel.id,
        "account_id": account.id,
        "platform": platform,
        "provenance": "csv",
        "rows_imported": imported,
    }
