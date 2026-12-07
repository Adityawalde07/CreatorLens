"""Tests for system health, readiness, config validation, and logging scrubbing."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from app.core.config import Settings
from app.core.constants import PRODUCT_NAME
from app.core.logging import scrub_sensitive_data
from app.main import create_app
from fastapi.testclient import TestClient


def test_health_endpoint() -> None:
    app = create_app()
    client = TestClient(app)
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["product"] == PRODUCT_NAME


def test_root_health_alias() -> None:
    app = create_app()
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_ready_returns_503_when_dependencies_unavailable() -> None:
    app = create_app()
    client = TestClient(app)
    with (
        patch("app.modules.system.router.get_engine", side_effect=RuntimeError("db down")),
        patch(
            "app.modules.system.router.redis.Redis.from_url", side_effect=RuntimeError("redis down")
        ),
    ):
        resp = client.get("/api/v1/ready")
    assert resp.status_code == 503
    data = resp.json()
    assert data["status"] == "degraded"
    assert data["checks"]["database"] == "unavailable"
    assert data["checks"]["redis"] == "unavailable"


def test_ready_returns_200_when_db_and_redis_ok() -> None:
    app = create_app()
    client = TestClient(app)
    mock_conn = MagicMock()
    mock_engine = MagicMock()
    mock_engine.connect.return_value.__enter__.return_value = mock_conn
    mock_redis = MagicMock()
    with (
        patch("app.modules.system.router.get_engine", return_value=mock_engine),
        patch("app.modules.system.router.redis.Redis.from_url", return_value=mock_redis),
    ):
        resp = client.get("/api/v1/ready")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ready", "checks": {"database": "ok", "redis": "ok"}}


def test_staging_refuses_default_secret_key() -> None:
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(APP_ENV="staging")


def test_logging_scrubs_secrets_and_emails() -> None:
    payload = {
        "access_token": "secret-jwt-value",
        "refresh_enc": "encrypted-blob",
        "password": "my-password",
        "user_email": "creator.person@example.com",
        "nested": {"reset_link": "https://app.local/reset?t=123"},
    }
    scrubbed = scrub_sensitive_data(payload)
    assert scrubbed["access_token"] == "[REDACTED]"
    assert scrubbed["refresh_enc"] == "[REDACTED]"
    assert scrubbed["password"] == "[REDACTED]"
    assert scrubbed["nested"]["reset_link"] == "[REDACTED]"
    assert "creator.person@example.com" not in scrubbed["user_email"]
    assert "***@example.com" in scrubbed["user_email"]
