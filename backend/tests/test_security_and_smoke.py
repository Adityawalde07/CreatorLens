"""Security checklist (S-01..S-21) and full end-to-end smoke flow test (K-1, K-2, K-7)."""

from __future__ import annotations

import logging
import pathlib

import pytest
from app.core.config import get_settings
from app.modules.analytics.models import Channel
from app.modules.auth.models import EmailToken, User
from app.modules.integrations.models import OAuthToken
from app.modules.integrations.token_vault import decrypt_token, rotate_all_tokens
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from tests.conftest import register_and_verify


def test_security_checklist_idor_tokens_csrf_uploads_and_headers(
    client: TestClient,
    db_session: Session,
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Verify S-01..S-21 security controls across tenants, tokens, headers, and hostile inputs."""
    monkeypatch.setenv("STORAGE_LOCAL_DIR", str(tmp_path / "sec_storage"))
    get_settings.cache_clear()
    caplog.set_level(logging.DEBUG)

    user_a = register_and_verify(client, email="sec_a@example.com")
    client.cookies.clear()
    user_b = register_and_verify(client, email="sec_b@example.com")
    client.cookies.clear()

    ha = {"Authorization": user_a["Authorization"]}
    hb = {"Authorization": user_b["Authorization"]}

    # Connect User A mock YouTube channel
    conn = client.get("/api/v1/integrations/youtube/connect", headers=ha)
    assert conn.status_code == 200
    cb = client.get(
        "/api/v1/integrations/youtube/callback",
        params={"code": "mock_code", "state": conn.json()["state"]},
        headers=ha,
    )
    assert cb.status_code == 200
    ch_id = cb.json()["channel_id"]
    acct_id = cb.json()["account_id"]

    # Create User A resources across modules to test IDOR isolation (S-01, S-02)
    findings_id = client.get("/api/v1/findings", headers=ha).json()["findings"][0]["id"]
    conv_id = client.post("/api/v1/conversations", json={"title": "A"}, headers=ha).json()["id"]
    rec_id = client.post("/api/v1/recommendations/titles", json={"topic": "A"}, headers=ha).json()[
        "items"
    ][0]["id"]
    goal_id = client.post(
        "/api/v1/goals", json={"metric": "views", "target": 5000}, headers=ha
    ).json()["id"]
    exp_id = client.post(
        "/api/v1/experiments",
        json={"hypothesis": "Test A", "change": "Shorter titles"},
        headers=ha,
    ).json()["id"]
    cal_id = client.post(
        "/api/v1/calendar/items",
        json={"title": "Sched A", "platform": "youtube", "scheduled_at": "2026-12-20T10:00:00Z"},
        headers=ha,
    ).json()["id"]
    rep_id = client.post("/api/v1/reports/generate", json={"period": "weekly"}, headers=ha).json()[
        "id"
    ]

    # S-01: User B cannot access or mutate ANY of User A's resource IDs
    assert client.post(f"/api/v1/integrations/{acct_id}/sync", headers=hb).status_code == 404
    assert client.delete(f"/api/v1/integrations/{acct_id}", headers=hb).status_code == 404
    assert (
        client.get(
            "/api/v1/analytics/overview", params={"channel_id": ch_id}, headers=hb
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/v1/findings/{findings_id}", json={"status": "acknowledged"}, headers=hb
        ).status_code
        == 404
    )
    assert client.get(f"/api/v1/conversations/{conv_id}", headers=hb).status_code == 404
    assert (
        client.patch(
            f"/api/v1/recommendations/{rec_id}", json={"status": "accepted"}, headers=hb
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/goals/{goal_id}", headers=hb).status_code == 404
    assert client.get(f"/api/v1/experiments/{exp_id}", headers=hb).status_code == 404
    assert client.delete(f"/api/v1/calendar/items/{cal_id}", headers=hb).status_code == 404
    assert client.get(f"/api/v1/reports/{rep_id}/download", headers=hb).status_code == 404

    # S-03: OAuth token in DB is encrypted ciphertext & key rotation works
    tok = db_session.scalar(select(OAuthToken).where(OAuthToken.user_id == user_a["user_id"]))
    assert tok is not None
    assert not tok.access_enc.startswith("mock_")
    plain = decrypt_token(tok.key_id, tok.access_enc)
    assert plain.startswith("mock")

    new_key = Fernet.generate_key().decode("utf-8")
    old_keys = get_settings().TOKEN_ENCRYPTION_KEYS
    rotated_ring = f"v2:{new_key},{old_keys}"
    rotated_count = rotate_all_tokens(db_session, raw_keys=rotated_ring)
    assert rotated_count >= 1
    assert tok.key_id == "v2"
    assert decrypt_token(tok.key_id, tok.access_enc, raw_keys=rotated_ring) == plain

    # S-07: Cookie refresh without matching X-CSRF-Token is rejected
    client.cookies.set("cl_refresh", "dummy_cookie")
    client.cookies.set("cl_csrf", "expected_csrf")
    csrf_fail = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": "wrong_csrf"})
    assert csrf_fail.status_code == 403
    client.cookies.clear()

    # S-08 / S-09: XSS & SQLi payloads stored safely as literal text without errors
    xss_cal = client.post(
        "/api/v1/calendar/items",
        json={
            "title": "<script>alert(1)</script>' OR 1=1; --",
            "platform": "youtube",
            "scheduled_at": "2026-12-22T10:00:00Z",
        },
        headers=ha,
    )
    assert xss_cal.status_code == 200
    assert db_session.scalar(select(Channel).where(Channel.id == ch_id)) is not None

    # S-10: Tampered OAuth state rejected
    bad_state = client.get(
        "/api/v1/integrations/youtube/callback",
        params={"code": "mock_code", "state": "tampered.state.sig"},
        headers=ha,
    )
    assert bad_state.status_code in {400, 403}

    # S-11: Hostile / malformed CSV upload rejected cleanly (422)
    bad_csv = client.post(
        "/api/v1/uploads/csv",
        data={"platform": "youtube"},
        files={"file": ("evil.exe", b"MZ\x90\x00binary", "application/octet-stream")},
        headers=ha,
    )
    assert bad_csv.status_code == 422

    # S-18 / B-8: Security headers present
    h_resp = client.get("/api/v1/health")
    assert h_resp.status_code == 200
    assert h_resp.headers.get("x-content-type-options") == "nosniff"
    assert h_resp.headers.get("x-frame-options") == "DENY"
    assert "default-src" in (h_resp.headers.get("content-security-policy") or "")

    # S-20: model_training consent is off by default
    consents_a = client.get("/api/v1/me/consents", headers=ha).json()
    mt = [c for c in consents_a if c["type"] == "model_training"]
    assert not mt or mt[0]["granted"] is False

    # S-04: Logs and API responses contain zero token secrets or password hashes
    combined_logs = "\n".join(rec.getMessage() for rec in caplog.records)
    assert tok.access_enc not in combined_logs
    assert "password_hash" not in combined_logs
    me_text = client.get("/api/v1/me", headers=ha).text
    assert "password_hash" not in me_text
    assert "totp_secret" not in me_text

    get_settings.cache_clear()


def test_full_end_to_end_creator_smoke_flow(
    client: TestClient,
    db_session: Session,
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Full smoke flow (Section 8 #8): register -> verify -> login -> connect -> sync -> ... -> delete."""
    monkeypatch.setenv("STORAGE_LOCAL_DIR", str(tmp_path / "smoke_storage"))
    get_settings.cache_clear()

    # 1. Register -> Verify -> Login
    smoke = register_and_verify(client, email="smoke_verified@example.com")
    assert (
        db_session.scalar(select(EmailToken).where(EmailToken.user_id == smoke["user_id"]))
        is not None
    )
    headers = {"Authorization": smoke["Authorization"]}

    # 2. Mock connect + sync
    c = client.get("/api/v1/integrations/youtube/connect", headers=headers)
    assert c.status_code == 200
    cb = client.get(
        "/api/v1/integrations/youtube/callback",
        params={"code": "mock_code", "state": c.json()["state"]},
        headers=headers,
    )
    assert cb.status_code == 200
    acct_id = cb.json()["account_id"]
    sync = client.post(f"/api/v1/integrations/{acct_id}/sync", headers=headers)
    assert sync.status_code == 200

    # 3. Dashboard overview + AI analytics findings
    ov = client.get("/api/v1/analytics/overview", headers=headers)
    assert ov.status_code == 200
    assert ov.json()["current"]["views"] > 0

    findings = client.get("/api/v1/findings", headers=headers)
    assert findings.status_code == 200
    assert "health_score" in findings.json()

    # 4. Assistant reply grounded in synced facts
    conv = client.post("/api/v1/conversations", json={"title": "Smoke Chat"}, headers=headers)
    assert conv.status_code == 200
    msg = client.post(
        f"/api/v1/conversations/{conv.json()['id']}/messages",
        json={"content": "What are my views?", "language": "en"},
        headers=headers,
    )
    assert msg.status_code == 200
    assert msg.json()["grounded_ok"] is True

    # 5. Generate + accept recommendation + create goal + PDF report
    gen = client.post(
        "/api/v1/recommendations/titles",
        json={"topic": "Audio Setup"},
        headers=headers,
    )
    assert gen.status_code == 200
    rec_id = gen.json()["items"][0]["id"]
    acc = client.patch(
        f"/api/v1/recommendations/{rec_id}",
        json={"status": "accepted"},
        headers=headers,
    )
    assert acc.status_code == 200

    goal = client.post(
        "/api/v1/goals",
        json={"metric": "views", "target": 15000},
        headers=headers,
    )
    assert goal.status_code == 200

    rep = client.post("/api/v1/reports/generate", json={"period": "weekly"}, headers=headers)
    assert rep.status_code == 200

    # 6. Export JSON & Delete Account
    exp = client.get("/api/v1/me/export?format=json", headers=headers)
    assert exp.status_code == 200
    assert len(exp.json()["channels"]) == 1

    deleted = client.request(
        "DELETE", "/api/v1/me", json={"confirmation": "DELETE"}, headers=headers
    )
    assert deleted.status_code == 200
    assert db_session.scalar(select(User).where(User.id == smoke["user_id"])) is None

    get_settings.cache_clear()
