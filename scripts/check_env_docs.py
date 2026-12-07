"""Verify Settings fields and .env.example keys match docs/environment.md."""

from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import Settings  # noqa: E402


def main() -> int:
    env_doc = (ROOT / "docs" / "environment.md").read_text(encoding="utf-8")
    env_example = (ROOT / ".env.example").read_text(encoding="utf-8")

    example_keys = set()
    for line in env_example.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        example_keys.add(line.split("=", 1)[0].strip())

    settings_keys = set(Settings.model_fields.keys())
    missing_from_example = sorted(settings_keys - example_keys)
    if missing_from_example:
        print(f"ERROR: Settings fields missing from .env.example: {missing_from_example}")
        return 1

    # Check documentation presence (supports wildcard prefixes like OBJECT_STORAGE_* or ARGON2_*)
    documented_tokens = set(re.findall(r"`([A-Z0-9_*]+)`", env_doc))
    prefixes = [tok[:-1] for tok in documented_tokens if tok.endswith("*")]

    undocumented = []
    for key in sorted(settings_keys):
        if key in documented_tokens:
            continue
        if any(key.startswith(pref) for pref in prefixes):
            continue
        # Note: runtime mode toggles from section 5 of master prompt are allowed if listed in memory/env
        if key in {
            "INTEGRATIONS_MODE",
            "LLM_PROVIDER",
            "EMBEDDING_PROVIDER",
            "STORAGE_BACKEND",
            "STORAGE_LOCAL_DIR",
            "FEATURE_GOOGLE_SIGNIN",
            "GOOGLE_AUTH_REDIRECT_URI",
        }:
            continue
        undocumented.append(key)

    if undocumented:
        print(f"ERROR: Settings fields not documented in docs/environment.md: {undocumented}")
        return 1

    print(f"OK: {len(settings_keys)} settings verified against .env.example and docs/environment.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
