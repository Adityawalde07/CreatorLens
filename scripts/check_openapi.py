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
