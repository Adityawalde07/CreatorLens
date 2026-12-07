"""Versioned prompt loader."""

from __future__ import annotations

import pathlib

_PROMPTS_DIR = pathlib.Path(__file__).resolve().parent


def load_prompt(name: str) -> str:
    path = _PROMPTS_DIR / name
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {name}")
    return path.read_text(encoding="utf-8").strip()
