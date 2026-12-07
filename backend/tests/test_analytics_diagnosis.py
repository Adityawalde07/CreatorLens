"""Tests for analytics, diagnosis rules, health score, heatmaps, and tenant isolation (E-1..E-10)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.modules.analytics.models import Channel, ContentItem
from app.modules.analytics.schemas import ContentMetricsItem
from app.modules.analytics.service import analyze_retention_bins
from app.modules.diagnosis.engine import compute_health_score, detect_findings
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from tests.conftest import register_and_verify


def _make_item(
    idx: int,
    *,
    days_ago: int,
    views: int = 1000,
    likes: int = 50,
    comments: int = 10,
    ctr: float = 0.055,
    avg_dur: float = 280.0,
    duration_s: int = 500,
    kind: str = "video",
    now: datetime,
) -> ContentMetricsItem:
    return ContentMetricsItem(
        id=f"item-{idx}",
        channel_id="ch-1",
        platform="youtube",
        kind=kind,
        title=f"Video {idx}",
        published_at=now - timedelta(days=days_ago),
        duration_s=duration_s,
        views=views,
        likes=likes,
        comments=comments,
        shares=5,
        saves=0,
        ctr=ctr,
        avg_view_duration=avg_dur,
        engagement_rate=round((likes + comments) / views, 4),
        provenance="api",
    )


def test_steady_channel_produces_no_weakness_findings() -> None:
    now = datetime.now(UTC)
    steady = [
        _make_item(i, days_ago=i * 4 + 1, views=1200, likes=60, comments=12, ctr=0.058, now=now)
        for i in range(12)
    ]
    findings = detect_findings(steady, now=now)
    assert findings == []
    health = compute_health_score(steady)
    assert health.total_score >= 75
    assert len(health.components) == 4
    assert "four equal 25-point pillars" in health.how_is_this_calculated


def test_troubled_channel_detects_all_expected_findings_with_evidence() -> None:
    now = datetime.now(UTC)
    # Earlier baseline: strong views, CTR, retention, engagement, regular cadence
    items = [
        _make_item(
            i,
            days_ago=65 - i * 4,
            views=2000,
            likes=100,
            comments=20,
            ctr=0.065,
            avg_dur=270.0,
            now=now,
        )
        for i in range(8)
    ]
    # 18-day gap, then recent weak uploads
    for j in range(5):
        items.append(
            _make_item(
                100 + j,
                days_ago=14 - j * 3,
                views=600,
                likes=6,
                comments=1,
                ctr=0.021,
                avg_dur=110.0,
                now=now,
            )
        )

    findings = detect_findings(items, now=now, retention_drop_pct=14)
    codes = {f.code for f in findings}
    assert {
        "irregular_uploads",
        "low_ctr",
        "low_retention",
        "low_engagement",
        "declining_views",
    }.issubset(codes)
    for f in findings:
        assert f.evidence
        assert f.confidence in ("low", "medium", "high")
        assert f.monitor_metric


def test_retention_drop_off_point() -> None:
    bins = [1.0, 0.92, 0.60, 0.56, 0.52, 0.50]
    drop_pct, early = analyze_retention_bins(bins)
    assert drop_pct == 40
    assert early == 0.92


def test_analytics_findings_charts_end_to_end_and_tenant_isolation(
    client: TestClient, db_session: Session
) -> None:
    user_a = register_and_verify(client, email="m3_a@example.com")
    client.cookies.clear()
    user_b = register_and_verify(client, email="m3_b@example.com")
    client.cookies.clear()

    ha = {"Authorization": user_a["Authorization"]}
    hb = {"Authorization": user_b["Authorization"]}

    # Connect & seed User A in mock mode
    conn = client.get("/api/v1/integrations/youtube/connect", headers=ha)
    state = conn.json()["state"]
    cb = client.get(
        "/api/v1/integrations/youtube/callback",
        params={"code": "mock_code", "state": state},
        headers=ha,
    )
    assert cb.status_code == 200
    ch_id = cb.json()["channel_id"]

    # Overview, timeseries, compare, content split
    ov = client.get("/api/v1/analytics/overview", headers=ha)
    assert ov.status_code == 200
    assert ov.json()["is_demo"] is True
    assert len(ov.json()["format_split"]) >= 2

    ts = client.get("/api/v1/analytics/timeseries?granularity=weekly", headers=ha)
    assert ts.status_code == 200
    assert len(ts.json()["points"]) > 0

    cmp = client.get("/api/v1/analytics/compare", headers=ha)
    assert cmp.status_code == 200
    assert "caveat" in cmp.json()

    shorts = client.get("/api/v1/analytics/content?kind_group=shorts", headers=ha)
    assert shorts.status_code == 200
    assert len(shorts.json()) > 0

    # Findings refresh & list
    f_res = client.post("/api/v1/findings/refresh", headers=ha)
    assert f_res.status_code == 200
    findings = f_res.json()["findings"]
    assert len(findings) >= 1
    assert f_res.json()["health_score"]["total_score"] > 0
    finding_id = findings[0]["id"]

    # Retention endpoint
    item_id = ov.json()["top_content"][0]["id"]
    ret = client.get(f"/api/v1/analytics/retention/{item_id}", headers=ha)
    assert ret.status_code == 200
    assert ret.json()["available"] is True
    assert len(ret.json()["bins"]) == 100

    # Charts return PNG bytes
    for chart_ep in (
        "/api/v1/charts/posting-time",
        "/api/v1/charts/correlation",
        "/api/v1/charts/upload-calendar",
        "/api/v1/charts/retention",
    ):
        img = client.get(chart_ep, headers=ha)
        assert img.status_code == 200
        assert img.headers["content-type"] == "image/png"
        assert img.content.startswith(b"\x89PNG")

    # Tenant isolation: User B cannot read any of User A's channel/content/findings/charts
    assert (
        client.get(f"/api/v1/analytics/overview?channel_id={ch_id}", headers=hb).status_code == 404
    )
    assert client.get(f"/api/v1/analytics/content/{item_id}", headers=hb).status_code == 404
    assert client.get(f"/api/v1/analytics/retention/{item_id}", headers=hb).status_code == 404
    assert client.get(f"/api/v1/findings/{finding_id}", headers=hb).status_code == 404
    assert (
        client.get(f"/api/v1/charts/posting-time?channel_id={ch_id}", headers=hb).status_code == 404
    )
    assert db_session.query(Channel).count() == 1
    assert db_session.query(ContentItem).count() >= 10
