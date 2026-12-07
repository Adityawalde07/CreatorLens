"""Tests for CSV schema validation, sanitization, and rejection of hostile uploads (C-6, S-11)."""

from __future__ import annotations

from app.modules.analytics.models import ContentItem
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from tests.conftest import register_and_verify


def test_csv_upload_valid_and_sanitizes_formulas(client: TestClient, db_session: Session) -> None:
    auth = register_and_verify(client, email="csv_ok@example.com")
    headers = {"Authorization": auth["Authorization"]}

    csv_body = (
        b"title,published_at,views,likes,comments,ctr,avg_view_duration\n"
        b"=CMD() Tutorial,2026-11-01,1200,65,8,4.5%,185\n"
        b"Lighting Desk Setup,2026-11-05,940,51,6,0.038,162\n"
    )

    resp = client.post(
        "/api/v1/uploads/csv",
        data={"platform": "youtube", "channel_title": "My CSV Channel"},
        files={"file": ("youtube_export.csv", csv_body, "text/csv")},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["rows_imported"] == 2
    assert resp.json()["provenance"] == "csv"

    items = list(
        db_session.scalars(select(ContentItem).where(ContentItem.user_id == auth["user_id"]))
    )
    assert len(items) == 2
    titles = sorted(it.title for it in items)
    assert titles[0].startswith("'=CMD()")


def test_csv_upload_rejects_bad_extension_and_missing_columns(client: TestClient) -> None:
    auth = register_and_verify(client, email="csv_bad@example.com")
    headers = {"Authorization": auth["Authorization"]}

    bad_ext = client.post(
        "/api/v1/uploads/csv",
        data={"platform": "youtube"},
        files={"file": ("malware.exe", b"not csv", "application/octet-stream")},
        headers=headers,
    )
    assert bad_ext.status_code == 422

    missing_cols = client.post(
        "/api/v1/uploads/csv",
        data={"platform": "youtube"},
        files={"file": ("bad.csv", b"title,likes\nTest,10\n", "text/csv")},
        headers=headers,
    )
    assert missing_cols.status_code == 422
    assert "published_at" in missing_cols.json()["detail"]
