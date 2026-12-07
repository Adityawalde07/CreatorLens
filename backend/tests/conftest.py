"""Shared pytest fixtures for CreatorLens AI backend tests."""

from __future__ import annotations

import os
from collections.abc import Generator

# Ensure test settings load before importing app modules
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("INTEGRATIONS_MODE", "mock")
os.environ.setdefault("LLM_PROVIDER", "fake")
os.environ.setdefault("EMBEDDING_PROVIDER", "stub")

import app.models  # noqa: F401
import pytest
from app.core.config import get_settings
from app.core.db import Base, get_db
from app.core.rate_limit import reset_in_memory_rate_limits
from app.main import create_app
from app.modules.auth.email import clear_test_outbox, get_test_outbox
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture()
def db_session(
    tmp_path: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> Generator[Session, None, None]:
    monkeypatch.setenv("MODEL_REGISTRY_PATH", str(tmp_path / "ml_artifacts"))  # type: ignore[operator]
    monkeypatch.setenv("STORAGE_LOCAL_DIR", str(tmp_path / "storage"))  # type: ignore[operator]
    get_settings.cache_clear()
    db_file = tmp_path / "test.db"  # type: ignore[operator]
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    testing_session = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    session = testing_session()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    get_settings.cache_clear()
    reset_in_memory_rate_limits()
    clear_test_outbox()

    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register_and_verify(
    client: TestClient,
    *,
    email: str = "creator@example.com",
    password: str = "StrongCreatorPass99",
    display_name: str = "Asha Creator",
) -> dict[str, str]:
    """Helper to register, verify email via test outbox, log in, and return auth headers + user_id."""
    clear_test_outbox()
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "display_name": display_name},
    )
    assert reg.status_code == 201, reg.text
    token = get_test_outbox()[-1].token
    assert token is not None

    ver = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert ver.status_code == 200, ver.text

    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    data = login.json()
    return {
        "user_id": data["user"]["id"],
        "access_token": data["access_token"],
        "csrf_token": data["csrf_token"],
        "Authorization": f"Bearer {data['access_token']}",
    }
