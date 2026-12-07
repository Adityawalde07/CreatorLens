"""Numeric grounding check and banned-claim filter for all GenAI outputs (G-8, S-14)."""

from __future__ import annotations

import json
import re
from typing import Any

BANNED_CLAIM_PATTERNS = (
    r"\bguaranteed\b",
    r"\bguarantee\s+(views|growth|followers|subscribers)\b",
    r"\bgo\s+viral\b",
    r"\bviral\s+hack\b",
    r"\b100%\s+viral\b",
    r"\binstant\s+(views|subscribers|followers|fame)\b",
    r"\bproven\s+to\s+cause\b",
)

_BANNED_RE = re.compile("|".join(BANNED_CLAIM_PATTERNS), re.IGNORECASE)
_NUM_RE = re.compile(r"(?<![A-Za-z0-9_])-?\d[\d,]*(?:\.\d+)?%?")

# Small structural list numbers (e.g. "1.", "2.", "15 seconds" in advice? No, check strictly!)
_ALLOWED_STRUCTURAL_INTS = {"1", "2", "3", "4", "5", "7", "15", "28", "30", "60", "90", "100"}


def contains_banned_claims(text: str) -> list[str]:
    """Return any matched banned-claim phrases found in text."""
    return [m.group(0) for m in _BANNED_RE.finditer(text or "")]


def scrub_banned_claims(text: str) -> str:
    """Replace banned phrases if any slip through in provider output."""
    cleaned = re.sub(r"\bguaranteed\b", "possible", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bgo\s+viral\b", "reach more viewers", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bviral\s+hack\b", "repeatable format", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(
        r"\binstant\s+(views|subscribers|followers)\b",
        r"gradual \1",
        cleaned,
        flags=re.IGNORECASE,
    )
    return cleaned


def _extract_numeric_tokens_from_data(data: Any) -> set[str]:
    serialized = json.dumps(data, ensure_ascii=False)
    tokens: set[str] = set()
    for raw in _NUM_RE.findall(serialized):
        norm = raw.replace(",", "").rstrip("%")
        tokens.add(norm)
        try:
            f = float(norm)
            tokens.add(f"{f:.1f}")
            tokens.add(f"{f:.2f}")
            if f.is_integer():
                tokens.add(str(int(f)))
        except ValueError:
            pass
    return tokens


def check_numeric_grounding(
    reply_text: str,
    tool_results: list[dict[str, Any]],
) -> tuple[bool, list[str]]:
    """Verify every quantitative number in reply_text appears in verified tool_results."""
    allowed = _extract_numeric_tokens_from_data(tool_results)
    ungrounded: list[str] = []

    for match in _NUM_RE.finditer(reply_text or ""):
        raw = match.group(0)
        norm = raw.replace(",", "").rstrip("%")
        # Allow small ordinal/window numbers when not attached to a decimal/percent
        if "." not in norm and "%" not in raw and norm in _ALLOWED_STRUCTURAL_INTS:
            continue
        if norm in allowed:
            continue
        # Also allow percentage scaled x100 (e.g. 0.052 -> 5.2%)
        try:
            val = float(norm)
            if (
                f"{val / 100:.4f}" in allowed
                or f"{val / 100:.3f}" in allowed
                or f"{val / 100:.2f}" in allowed
            ):
                continue
            if str(abs(val)) in allowed or f"{abs(val):.1f}" in allowed:
                continue
        except ValueError:
            pass
        ungrounded.append(raw)

    return len(ungrounded) == 0, ungrounded
