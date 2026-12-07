"""Verify FastAPI OpenAPI schema covers expected endpoints or documents gaps."""

from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.main import create_app  # noqa: E402

# Grows milestone by milestone; every endpoint in architecture.md section 11 is verified here.
REQUIRED_PATHS_BY_MILESTONE = [
    "/api/v1/health",
    "/api/v1/ready",
    "/api/v1/demo/overview",
    "/api/v1/auth/register",
    "/api/v1/auth/verify-email",
    "/api/v1/auth/login",
    "/api/v1/auth/logout",
    "/api/v1/auth/refresh",
    "/api/v1/auth/forgot-password",
    "/api/v1/auth/reset-password",
    "/api/v1/auth/2fa/enable",
    "/api/v1/auth/2fa/verify",
    "/api/v1/auth/sessions",
    "/api/v1/auth/sessions/{session_id}",
    "/api/v1/me",
    "/api/v1/me/consents",
    "/api/v1/integrations",
    "/api/v1/integrations/availability",
    "/api/v1/integrations/{platform}/connect",
    "/api/v1/integrations/{platform}/callback",
    "/api/v1/integrations/{account_id}/sync",
    "/api/v1/integrations/{account_id}",
    "/api/v1/uploads/csv",
    "/api/v1/analytics/overview",
    "/api/v1/analytics/timeseries",
    "/api/v1/analytics/compare",
    "/api/v1/analytics/content",
    "/api/v1/analytics/content/{content_id}",
    "/api/v1/analytics/retention/{content_id}",
    "/api/v1/findings",
    "/api/v1/findings/refresh",
    "/api/v1/findings/{finding_id}",
    "/api/v1/charts/posting-time",
    "/api/v1/charts/correlation",
    "/api/v1/charts/upload-calendar",
    "/api/v1/charts/retention",
    "/api/v1/predictions/idea",
    "/api/v1/predictions/content/{content_id}",
    "/api/v1/ml/train",
    "/api/v1/ml/models",
    "/api/v1/ml/forecast/subscribers",
    "/api/v1/ml/clusters",
    "/api/v1/ml/anomalies",
    "/api/v1/ml/monitoring",
    "/api/v1/conversations",
    "/api/v1/conversations/{conversation_id}",
    "/api/v1/conversations/{conversation_id}/messages",
    "/api/v1/recommendations",
    "/api/v1/recommendations/{rec_id}",
    "/api/v1/recommendations/{rec_id}/outcome",
    "/api/v1/recommendations/{rec_id}/measure",
    "/api/v1/recommendations/titles",
    "/api/v1/recommendations/descriptions",
    "/api/v1/recommendations/tags",
    "/api/v1/recommendations/ideas",
    "/api/v1/recommendations/thumbnail-tips",
    "/api/v1/recommendations/posting-times",
    "/api/v1/genai/comments/analyse",
    "/api/v1/genai/weekly-brief",
    "/api/v1/genai/usage",
    "/api/v1/goals",
    "/api/v1/goals/{goal_id}",
    "/api/v1/learning/plan",
    "/api/v1/learning/tasks/{task_id}",
    "/api/v1/experiments",
    "/api/v1/experiments/{experiment_id}/close",
    "/api/v1/benchmarks/{channel_id}",
    "/api/v1/calendar/items",
    "/api/v1/calendar/items/{item_id}",
    "/api/v1/reports",
    "/api/v1/reports/generate",
    "/api/v1/reports/{report_id}/download",
    "/api/v1/thumbnails/analyse",
    "/api/v1/me/export",
    "/api/v1/auth/google/connect",
    "/api/v1/auth/google/callback",
]


def main() -> int:
    app = create_app()
    schema = app.openapi()
    paths = set(schema.get("paths", {}).keys())
    missing = [p for p in REQUIRED_PATHS_BY_MILESTONE if p not in paths]
    if missing:
        print(f"ERROR: Missing required OpenAPI paths: {missing}")
        return 1
    print(f"OK: OpenAPI schema contains {len(paths)} routes; all milestone paths present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
