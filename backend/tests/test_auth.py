"""Comprehensive auth, session rotation, 2FA, CSRF, lockout, and security header tests."""

from __future__ import annotations

import pyotp
from app.modules.auth.email import clear_test_outbox, get_test_outbox
from fastapi.testclient import TestClient
from tests.conftest import register_and_verify


def test_register_password_rules_and_verify_single_use(client: TestClient) -> None:
    # Reject short or breached passwords
    bad_short = client.post(
        "/api/v1/auth/register",
        json={"email": "a@example.com", "password": "short"},
    )
    assert bad_short.status_code == 422

    bad_breached = client.post(
        "/api/v1/auth/register",
        json={"email": "a@example.com", "password": "password1234"},
    )
    assert bad_breached.status_code == 422

    # Valid registration
    ok = client.post(
        "/api/v1/auth/register",
        json={
            "email": "asha@example.com",
            "password": "StrongCreatorPass99",
            "display_name": "Asha",
        },
    )
    assert ok.status_code == 201
    token = get_test_outbox()[-1].token
    assert token

    # Verify works once, fails on reuse
    v1 = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert v1.status_code == 200
    assert v1.json()["email_verified_at"] is not None

    v2 = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert v2.status_code == 401


def test_security_headers_and_csrf_enforcement(client: TestClient) -> None:
    auth = register_and_verify(client, email="csrf@example.com")

    # Security headers present on responses
    me = client.get("/api/v1/me", headers={"Authorization": auth["Authorization"]})
    assert me.status_code == 200
    assert me.headers["X-Content-Type-Options"] == "nosniff"
    assert me.headers["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in me.headers

    # Cookie-based state change without X-CSRF-Token must fail with 403
    client.cookies.set("cl_access", auth["access_token"])
    client.cookies.set("cl_csrf", auth["csrf_token"])
    no_csrf = client.patch("/api/v1/me", json={"display_name": "ShouldFail"})
    assert no_csrf.status_code == 403

    # With matching X-CSRF-Token succeeds
    with_csrf = client.patch(
        "/api/v1/me",
        json={"display_name": "Asha Updated"},
        headers={"X-CSRF-Token": auth["csrf_token"]},
    )
    assert with_csrf.status_code == 200
    assert with_csrf.json()["display_name"] == "Asha Updated"


def test_refresh_rotation_and_reuse_detection(client: TestClient) -> None:
    register_and_verify(client, email="rot@example.com", password="StrongCreatorPass99")
    first_refresh = client.cookies.get("cl_refresh")
    first_csrf = client.cookies.get("cl_csrf")
    assert first_refresh and first_csrf

    # First refresh succeeds and rotates refresh token
    r1 = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": first_csrf})
    assert r1.status_code == 200
    second_refresh = client.cookies.get("cl_refresh")
    assert second_refresh and second_refresh != first_refresh

    # Replaying the old refresh token triggers reuse detection and revokes the session family
    r_replay = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first_refresh},
        headers={"X-CSRF-Token": r1.json()["csrf_token"]},
    )
    # Clear cookies so body token is tested directly
    client.cookies.clear()
    r_replay = client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert r_replay.status_code == 401

    # Even the newer token in that family is now revoked
    r_after = client.post("/api/v1/auth/refresh", json={"refresh_token": second_refresh})
    assert r_after.status_code == 401


def test_account_lockout_and_password_reset(client: TestClient) -> None:
    register_and_verify(client, email="lock@example.com", password="StrongCreatorPass99")
    for _ in range(5):
        bad = client.post(
            "/api/v1/auth/login",
            json={"email": "lock@example.com", "password": "WrongPassword99"},
        )
        assert bad.status_code == 401

    # 6th attempt even with right password is locked out
    locked = client.post(
        "/api/v1/auth/login",
        json={"email": "lock@example.com", "password": "StrongCreatorPass99"},
    )
    assert locked.status_code == 401
    assert "locked" in locked.json()["detail"].lower()

    # Password reset clears lockout and allows new password
    clear_test_outbox()
    fp = client.post("/api/v1/auth/forgot-password", json={"email": "lock@example.com"})
    assert fp.status_code == 200
    reset_token = get_test_outbox()[-1].token
    assert reset_token

    rp = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "BrandNewStrongPass88"},
    )
    assert rp.status_code == 200

    # Reset token cannot be reused
    rp_reuse = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "AnotherStrongPass77"},
    )
    assert rp_reuse.status_code == 401

    # Login with new password works
    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "lock@example.com", "password": "BrandNewStrongPass88"},
    )
    assert ok.status_code == 200


def test_totp_2fa_lifecycle_and_recovery_codes(client: TestClient) -> None:
    auth = register_and_verify(client, email="twofa@example.com", password="StrongCreatorPass99")
    headers = {"Authorization": auth["Authorization"]}

    setup = client.post("/api/v1/auth/2fa/enable", headers=headers)
    assert setup.status_code == 200
    uri = setup.json()["otpauth_uri"]
    recovery_codes = setup.json()["recovery_codes"]
    assert len(recovery_codes) == 8

    secret = uri.split("secret=")[1].split("&")[0]
    code = pyotp.TOTP(secret).now()
    ver = client.post("/api/v1/auth/2fa/verify", json={"code": code}, headers=headers)
    assert ver.status_code == 200

    # Login without TOTP must fail
    no_totp = client.post(
        "/api/v1/auth/login",
        json={"email": "twofa@example.com", "password": "StrongCreatorPass99"},
    )
    assert no_totp.status_code == 401

    # Login with recovery code succeeds
    with_recovery = client.post(
        "/api/v1/auth/login",
        json={
            "email": "twofa@example.com",
            "password": "StrongCreatorPass99",
            "recovery_code": recovery_codes[0],
        },
    )
    assert with_recovery.status_code == 200

    # Reusing the same recovery code fails
    reuse_recovery = client.post(
        "/api/v1/auth/login",
        json={
            "email": "twofa@example.com",
            "password": "StrongCreatorPass99",
            "recovery_code": recovery_codes[0],
        },
    )
    assert reuse_recovery.status_code == 401


def test_consents_default_model_training_off(client: TestClient) -> None:
    auth = register_and_verify(client, email="consent@example.com")
    headers = {"Authorization": auth["Authorization"]}

    consents = client.get("/api/v1/me/consents", headers=headers)
    assert consents.status_code == 200
    by_type = {c["type"]: c for c in consents.json()}
    assert by_type["model_training"]["granted"] is False
