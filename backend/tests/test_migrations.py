"""Tests for Alembic migrations upgrade/downgrade and PostgreSQL RLS policy definitions (C-1, C-2)."""

from __future__ import annotations

import pathlib

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

BACKEND_DIR = pathlib.Path(__file__).resolve().parent.parent


def test_alembic_upgrade_and_downgrade_cleanly(tmp_path: pathlib.Path) -> None:
    db_path = tmp_path / "mig_test.db"
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")

    command.upgrade(cfg, "head")

    engine = create_engine(f"sqlite:///{db_path}")
    tables = set(inspect(engine).get_table_names())
    engine.dispose()

    expected = {
        "users",
        "user_profiles",
        "sessions",
        "email_tokens",
        "consents",
        "connected_accounts",
        "oauth_tokens",
        "channels",
        "content_items",
        "channel_snapshots",
        "content_snapshots",
        "retention_curves",
        "thumbnail_features",
        "content_embeddings",
        "findings",
        "recommendations",
        "recommendation_outcomes",
        "predictions",
        "model_versions",
        "goals",
        "learning_plans",
        "learning_tasks",
        "experiments",
        "experiment_observations",
        "conversations",
        "messages",
        "ai_usage",
        "calendar_items",
        "reports",
        "audit_logs",
        "benchmark_groups",
        "public_comments",
    }
    assert expected.issubset(tables)

    command.downgrade(cfg, "base")
    engine = create_engine(f"sqlite:///{db_path}")
    remaining = set(inspect(engine).get_table_names()) - {"alembic_version"}
    engine.dispose()
    assert remaining == set()

    # Re-upgrade to confirm idempotency
    command.upgrade(cfg, "head")


def test_rls_policies_declared_for_all_user_owned_tables() -> None:
    mig_text = (BACKEND_DIR / "alembic" / "versions" / "0001_initial_schema.py").read_text(
        encoding="utf-8"
    )
    assert "ENABLE ROW LEVEL SECURITY" in mig_text
    assert "FORCE ROW LEVEL SECURITY" in mig_text
    assert "app.current_user_id" in mig_text
    for tbl in (
        "connected_accounts",
        "oauth_tokens",
        "channels",
        "content_items",
        "findings",
        "recommendations",
        "conversations",
        "reports",
        "experiments",
        "sessions",
    ):
        assert f'"{tbl}"' in mig_text


@pytest.mark.parametrize("endpoint", ["/api/v1/health", "/api/v1/demo/overview"])
def test_public_endpoints_accessible(client, endpoint: str) -> None:
    resp = client.get(endpoint)
    assert resp.status_code == 200
