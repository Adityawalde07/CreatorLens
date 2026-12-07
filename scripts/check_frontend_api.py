"""Verify frontend API calls target existing backend FastAPI routes."""

from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.main import create_app  # noqa: E402

CALL_RE = re.compile(
    r"""api\s*\.\s*(get|post|put|patch|delete)\(\s*[`'"]([^`'"]+)[`'"]""",
    re.MULTILINE,
)


def normalize_backend_path(path: str) -> str:
    if path.startswith("/api/v1"):
        path = path[len("/api/v1") :]
    return re.sub(r"\{[^}]+\}", "{}", path or "/")


def normalize_frontend_path(path: str) -> str:
    path = path.split("?")[0]
    return re.sub(r"\$\{[^}]+\}", "{}", path)


def main() -> int:
    app = create_app()
    schema = app.openapi()
    backend_routes: set[tuple[str, str]] = set()
    for path, methods in schema.get("paths", {}).items():
        norm = normalize_backend_path(path)
        for method in methods:
            if method.lower() in {"get", "post", "put", "patch", "delete"}:
                backend_routes.add((method.upper(), norm))

    src_dir = ROOT / "frontend" / "src"
    checked = 0
    mismatches = []
    for file_path in src_dir.rglob("*"):
        if file_path.suffix not in {".js", ".jsx"} or ".test." in file_path.name:
            continue
        text = file_path.read_text(encoding="utf-8")
        for method, raw_url in CALL_RE.findall(text):
            checked += 1
            norm_url = normalize_frontend_path(raw_url)
            if (method.upper(), norm_url) not in backend_routes:
                mismatches.append((str(file_path.relative_to(ROOT)), method.upper(), raw_url))

    if mismatches:
        print(f"ERROR: Frontend API calls without matching backend route: {mismatches}")
        return 1

    print(f"OK: Verified {checked} frontend API calls against {len(backend_routes)} backend routes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
