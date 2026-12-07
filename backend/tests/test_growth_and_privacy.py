"""Tests for M6 growth system: outcomes, goals, learning, experiments, PDF, vision, privacy."""

from __future__ import annotations

import pathlib
from datetime import UTC
from io import BytesIO

import httpx
import pytest
import respx
from app.core.config import get_settings
from app.modules.analytics.models import Channel, ContentItem
from app.modules.auth.models import User
from app.modules.integrations.models import OAuthToken
from app.modules.tracking.models import Recommendation
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session
from tests.conftest import register_and_verify


def _make_test_png() -> bytes:
    img = Image.new("RGB", (1280, 720), color=(90, 60, 200))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_growth_lifecycle_reports_vision_and_tenant_isolation(
    client: TestClient,
    db_session: Session,
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("STORAGE_LOCAL_DIR", str(tmp_path / "storage"))
    get_settings.cache_clear()

    user_a = register_and_verify(client, email="m6_a@example.com")
    client.cookies.clear()
    user_b = register_and_verify(client, email="m6_b@example.com")
    client.cookies.clear()

    ha = {"Authorization": user_a["Authorization"]}
    hb = {"Authorization": user_b["Authorization"]}

    # Connect mock channel for User A
    conn = client.get("/api/v1/integrations/youtube/connect", headers=ha)
    cb = client.get(
        "/api/v1/integrations/youtube/callback",
        params={"code": "mock_code", "state": conn.json()["state"]},
        headers=ha,
    )
    ch_id = cb.json()["channel_id"]

    # 1. Recommendation lifecycle + outcome measurement
    gen = client.post("/api/v1/recommendations/titles", json={"topic": "Camera Setup"}, headers=ha)
    assert gen.status_code == 200
    rec_id = gen.json()["items"][0]["id"]

    acc = client.patch(f"/api/v1/recommendations/{rec_id}", json={"status": "accepted"}, headers=ha)
    assert acc.status_code == 200
    assert acc.json()["baseline"] is not None

    done = client.patch(f"/api/v1/recommendations/{rec_id}", json={"status": "done"}, headers=ha)
    assert done.status_code == 200
    assert done.json()["status"] == "measuring"

    too_early = client.post(f"/api/v1/recommendations/{rec_id}/measure", headers=ha)
    assert too_early.status_code == 200
    assert too_early.json()["status"] == "measuring"

    forced_empty = client.post(
        f"/api/v1/recommendations/{rec_id}/measure?force_window_complete=true",
        headers=ha,
    )
    assert forced_empty.status_code == 200
    assert forced_empty.json()["status"] == "insufficient_data"

    # Place done_at at the 4th most recent video so >=3 uploads exist after and >=10 before
    rec_row = db_session.scalar(select(Recommendation).where(Recommendation.id == rec_id))
    assert rec_row is not None
    ch_items = list(
        db_session.scalars(
            select(ContentItem)
            .where(ContentItem.channel_id == ch_id)
            .order_by(ContentItem.published_at.asc())
        )
    )
    assert len(ch_items) >= 8
    split_ts = ch_items[-4].published_at
    rec_row.done_at = split_ts if split_ts.tzinfo else split_ts.replace(tzinfo=UTC)
    db_session.commit()

    measured = client.post(
        f"/api/v1/recommendations/{rec_id}/measure?force_window_complete=true",
        headers=ha,
    )
    assert measured.status_code == 200
    assert measured.json()["status"] == "result"
    assert "Observed change" in measured.json()["delta"]["label"]
    assert "does not prove cause" in measured.json()["caveat"]

    # 2. Goals + 30-day Learning Plan
    goal = client.post("/api/v1/goals", json={"metric": "views", "target": 10000}, headers=ha)
    assert goal.status_code == 200
    assert client.get("/api/v1/goals", headers=ha).status_code == 200

    plan = client.get("/api/v1/learning/plan", headers=ha)
    assert plan.status_code == 200
    task_id = plan.json()["tasks"][0]["id"]
    assert (
        client.patch(
            f"/api/v1/learning/tasks/{task_id}", json={"status": "done"}, headers=ha
        ).status_code
        == 200
    )

    # 3. Experiment Lab
    exp = client.post(
        "/api/v1/experiments",
        json={"hypothesis": "Shorter titles lift CTR", "change": "Keep titles under 45 chars"},
        headers=ha,
    )
    assert exp.status_code == 200
    exp_id = exp.json()["id"]
    closed = client.post(
        f"/api/v1/experiments/{exp_id}/close",
        json={"notes": "Tested 3 uploads", "treated_views_override": 1400},
        headers=ha,
    )
    assert closed.status_code == 200
    assert closed.json()["result"]["label"] == "Observed change"

    # 4. Content Calendar CRUD
    cal = client.post(
        "/api/v1/calendar/items",
        json={
            "title": "Audio Test Video",
            "platform": "youtube",
            "scheduled_at": "2026-12-15T14:00:00Z",
        },
        headers=ha,
    )
    assert cal.status_code == 200
    cal_id = cal.json()["id"]
    assert client.get("/api/v1/calendar/items", headers=ha).status_code == 200
    assert client.delete(f"/api/v1/calendar/items/{cal_id}", headers=ha).status_code == 200

    # 5. PDF Report + Signed Download + Tenant Isolation
    rep = client.post("/api/v1/reports/generate", json={"period": "weekly"}, headers=ha)
    assert rep.status_code == 200
    dl_url = rep.json()["download_url"]
    rep_id = rep.json()["id"]

    pdf = client.get(dl_url, headers=ha)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")

    # Tampered signature rejected (S-21)
    bad_sig = client.get(f"/api/v1/reports/{rep_id}/download?exp=9999999999&sig=bad", headers=ha)
    assert bad_sig.status_code == 403
    # User B cannot download User A's report
    assert client.get(dl_url, headers=hb).status_code == 404

    # 6. Thumbnail analysis (valid PNG + hostile upload rejected)
    thumb_ok = client.post(
        "/api/v1/thumbnails/analyse",
        files={"file": ("thumb.png", _make_test_png(), "image/png")},
        headers=ha,
    )
    assert thumb_ok.status_code == 200
    assert thumb_ok.json()["width"] == 1280
    assert "do not predict popularity" in thumb_ok.json()["note"]

    thumb_bad = client.post(
        "/api/v1/thumbnails/analyse",
        files={"file": ("fake.png", b"not actually a png", "image/png")},
        headers=ha,
    )
    assert thumb_bad.status_code == 422

    # 7. Benchmarking feature flag off -> 403, on -> 200
    assert client.get(f"/api/v1/benchmarks/{ch_id}", headers=ha).status_code == 403
    monkeypatch.setenv("FEATURE_BENCHMARKING", "true")
    get_settings.cache_clear()
    bm = client.get(f"/api/v1/benchmarks/{ch_id}", headers=ha)
    assert bm.status_code == 200
    assert bm.json()["provenance"] == "public"

    get_settings.cache_clear()


def test_privacy_export_hard_delete_and_google_signin_flag(
    client: TestClient,
    db_session: Session,
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("STORAGE_LOCAL_DIR", str(tmp_path / "storage"))
    get_settings.cache_clear()

    user_a = register_and_verify(client, email="priv_a@example.com")
    ha = {"Authorization": user_a["Authorization"]}

    conn = client.get("/api/v1/integrations/youtube/connect", headers=ha)
    client.get(
        "/api/v1/integrations/youtube/callback",
        params={"code": "mock_code", "state": conn.json()["state"]},
        headers=ha,
    )
    client.post("/api/v1/reports/generate", json={"period": "monthly"}, headers=ha)

    # Export JSON & CSV
    exp_json = client.get("/api/v1/me/export?format=json", headers=ha)
    assert exp_json.status_code == 200
    assert "password_hash" not in exp_json.text
    assert "access_enc" not in exp_json.text
    assert len(exp_json.json()["channels"]) == 1

    exp_csv = client.get("/api/v1/me/export?format=csv", headers=ha)
    assert exp_csv.status_code == 200
    assert "channel" in exp_csv.text

    # Delete account requires DELETE confirmation
    bad_del = client.request("DELETE", "/api/v1/me", json={"confirmation": "nope"}, headers=ha)
    assert bad_del.status_code == 422

    ok_del = client.request("DELETE", "/api/v1/me", json={"confirmation": "DELETE"}, headers=ha)
    assert ok_del.status_code == 200

    assert db_session.scalar(select(User).where(User.id == user_a["user_id"])) is None
    assert db_session.scalar(select(Channel).where(Channel.user_id == user_a["user_id"])) is None
    assert (
        db_session.scalar(select(OAuthToken).where(OAuthToken.user_id == user_a["user_id"])) is None
    )

    # B-10 Google sign-in behind flag
    assert client.get("/api/v1/auth/google/connect").status_code == 403
    monkeypatch.setenv("FEATURE_GOOGLE_SIGNIN", "true")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "g-client")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "g-secret")
    get_settings.cache_clear()

    g_start = client.get("/api/v1/auth/google/connect")
    assert g_start.status_code == 200
    state = g_start.json()["state"]
    with respx.mock() as mock_g:
        mock_g.post("https://oauth2.googleapis.com/token").mock(
            return_value=httpx.Response(200, json={"access_token": "g_acc"})
        )
        mock_g.get("https://openidconnect.googleapis.com/v1/userinfo").mock(
            return_value=httpx.Response(
                200,
                json={
                    "sub": "google-sub-123",
                    "email": "gsignin@example.com",
                    "name": "Google Creator",
                },
            )
        )
        g_cb = client.get("/api/v1/auth/google/callback", params={"code": "g-code", "state": state})
        assert g_cb.status_code == 200
        assert "access_token" in g_cb.json()

    get_settings.cache_clear()
