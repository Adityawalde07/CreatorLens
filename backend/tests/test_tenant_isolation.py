"""Tenant isolation and demo data provenance tests (S-01, S-02, C-2, C-5)."""

from __future__ import annotations

from app.modules.analytics.models import Channel, ContentItem
from app.modules.ingestion.demo_data import seed_demo_channel_for_user
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from tests.conftest import register_and_verify


def test_user_a_cannot_list_or_revoke_user_b_sessions(client: TestClient) -> None:
    user_a = register_and_verify(client, email="usera@example.com")
    client.cookies.clear()
    user_b = register_and_verify(client, email="userb@example.com")
    client.cookies.clear()

    b_sessions = client.get(
        "/api/v1/auth/sessions",
        headers={"Authorization": user_b["Authorization"]},
    )
    assert b_sessions.status_code == 200
    b_session_id = b_sessions.json()[0]["id"]

    # User A cannot see User B's session in their list
    a_sessions = client.get(
        "/api/v1/auth/sessions",
        headers={"Authorization": user_a["Authorization"]},
    )
    assert b_session_id not in {s["id"] for s in a_sessions.json()}

    # User A attempting to revoke User B's session must get 404
    revoke = client.delete(
        f"/api/v1/auth/sessions/{b_session_id}",
        headers={"Authorization": user_a["Authorization"]},
    )
    assert revoke.status_code == 404


def test_demo_generator_tags_provenance_and_isolates_user_id(db_session: Session) -> None:
    from app.modules.auth.service import register_user

    u1 = register_user(
        db_session,
        email="demo1@example.com",
        password="StrongPassword123",
        display_name="Demo 1",
    )
    u2 = register_user(
        db_session,
        email="demo2@example.com",
        password="StrongPassword123",
        display_name="Demo 2",
    )

    ch1 = seed_demo_channel_for_user(db_session, user_id=u1.id, platform="youtube", video_count=12)
    assert ch1.provenance == "demo"
    assert "Demo data" in ch1.title

    u2_channels = list(db_session.scalars(select(Channel).where(Channel.user_id == u2.id)))
    assert u2_channels == []

    u1_items = list(db_session.scalars(select(ContentItem).where(ContentItem.user_id == u1.id)))
    assert len(u1_items) == 12
    assert all(item.provenance == "demo" for item in u1_items)
