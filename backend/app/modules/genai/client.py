"""Provider-agnostic LLM client with env model names, retries, and monthly quota (G-1)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import set_rls_user
from app.core.errors import ExternalServiceError, QuotaExceededError
from app.modules.diagnosis.models import AIUsage


@dataclass
class LLMResult:
    text: str
    tokens_in: int
    tokens_out: int
    provider: str
    model: str


def _current_month() -> str:
    return datetime.now(UTC).strftime("%Y-%m")


def get_user_ai_usage(db: Session, *, user_id: str, plan_tier: str = "free") -> dict[str, Any]:
    set_rls_user(db, user_id)
    settings = get_settings()
    month = _current_month()
    quota = (
        settings.AI_MONTHLY_QUOTA_PAID if plan_tier == "paid" else settings.AI_MONTHLY_QUOTA_FREE
    )
    row = db.scalar(select(AIUsage).where(AIUsage.user_id == user_id, AIUsage.month == month))
    used = (row.tokens_in + row.tokens_out) if row else 0
    return {
        "month": month,
        "tokens_in": row.tokens_in if row else 0,
        "tokens_out": row.tokens_out if row else 0,
        "total_tokens": used,
        "monthly_quota": quota,
        "remaining_tokens": max(0, quota - used),
    }


def check_and_consume_ai_quota(
    db: Session,
    *,
    user_id: str,
    plan_tier: str,
    tokens_in: int,
    tokens_out: int,
) -> None:
    """Enforce per-user monthly token quota and record usage."""
    set_rls_user(db, user_id)
    settings = get_settings()
    month = _current_month()
    quota = (
        settings.AI_MONTHLY_QUOTA_PAID if plan_tier == "paid" else settings.AI_MONTHLY_QUOTA_FREE
    )

    row = db.scalar(select(AIUsage).where(AIUsage.user_id == user_id, AIUsage.month == month))
    current_total = (row.tokens_in + row.tokens_out) if row else 0
    if current_total >= quota:
        raise QuotaExceededError(
            f"Monthly AI quota ({quota:,} tokens) reached for {month}. Resets next month."
        )

    if row is None:
        row = AIUsage(
            user_id=user_id,
            month=month,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost_est=round((tokens_in + tokens_out) * 0.000002, 6),
        )
        db.add(row)
    else:
        row.tokens_in += tokens_in
        row.tokens_out += tokens_out
        row.cost_est = round((row.tokens_in + row.tokens_out) * 0.000002, 6)
    db.flush()


class LLMClient:
    """Thin provider-agnostic client supporting fake, anthropic, openai, and gemini."""

    def __init__(self, http_client: httpx.Client | None = None) -> None:
        self._client = http_client

    def generate(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        fast: bool = False,
        fake_response: str = "",
    ) -> LLMResult:
        settings = get_settings()
        provider = settings.LLM_PROVIDER
        model = settings.LLM_MODEL_FAST if fast else settings.LLM_MODEL_DEFAULT

        if provider == "fake":
            text = fake_response or "[Sample output from offline fake LLM provider]"
            est_in = max(12, len(system_prompt.split()) + len(user_prompt.split()))
            est_out = max(12, len(text.split()))
            return LLMResult(
                text=text,
                tokens_in=est_in,
                tokens_out=est_out,
                provider="fake",
                model="fake-deterministic",
            )

        if not settings.LLM_API_KEY:
            raise ExternalServiceError(
                f"LLM_API_KEY is not configured for provider '{provider}'.",
                status_code=503,
            )
        if not model:
            raise ExternalServiceError(
                "LLM_MODEL_DEFAULT / LLM_MODEL_FAST must be set via environment variables.",
                status_code=503,
            )

        last_exc: Exception | None = None
        for _attempt in range(2):
            try:
                if provider == "openai":
                    return self._call_openai(
                        api_key=settings.LLM_API_KEY,
                        model=model,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        max_tokens=settings.LLM_MAX_TOKENS,
                        timeout_s=settings.LLM_TIMEOUT_S,
                    )
                if provider == "anthropic":
                    return self._call_anthropic(
                        api_key=settings.LLM_API_KEY,
                        model=model,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        max_tokens=settings.LLM_MAX_TOKENS,
                        timeout_s=settings.LLM_TIMEOUT_S,
                    )
                if provider == "gemini":
                    return self._call_gemini(
                        api_key=settings.LLM_API_KEY,
                        model=model,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        max_tokens=settings.LLM_MAX_TOKENS,
                        timeout_s=settings.LLM_TIMEOUT_S,
                    )
            except httpx.HTTPError as exc:
                last_exc = exc
                continue
        raise ExternalServiceError(f"LLM provider request failed: {last_exc}")

    def _get_client(self, timeout_s: int) -> tuple[httpx.Client, bool]:
        if self._client is not None:
            return self._client, False
        return httpx.Client(timeout=float(timeout_s)), True

    def _call_openai(
        self,
        *,
        api_key: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int,
        timeout_s: int,
    ) -> LLMResult:
        client, should_close = self._get_client(timeout_s)
        try:
            resp = client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": model,
                    "max_tokens": max_tokens,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            return LLMResult(
                text=str(text),
                tokens_in=int(usage.get("prompt_tokens", 50)),
                tokens_out=int(usage.get("completion_tokens", 50)),
                provider="openai",
                model=model,
            )
        finally:
            if should_close:
                client.close()

    def _call_anthropic(
        self,
        *,
        api_key: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int,
        timeout_s: int,
    ) -> LLMResult:
        client, should_close = self._get_client(timeout_s)
        try:
            resp = client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                },
                json={
                    "model": model,
                    "max_tokens": max_tokens,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            text = "".join(
                block.get("text", "")
                for block in data.get("content", [])
                if block.get("type") == "text"
            )
            usage = data.get("usage", {})
            return LLMResult(
                text=text,
                tokens_in=int(usage.get("input_tokens", 50)),
                tokens_out=int(usage.get("output_tokens", 50)),
                provider="anthropic",
                model=model,
            )
        finally:
            if should_close:
                client.close()

    def _call_gemini(
        self,
        *,
        api_key: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int,
        timeout_s: int,
    ) -> LLMResult:
        client, should_close = self._get_client(timeout_s)
        try:
            resp = client.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                params={"key": api_key},
                json={
                    "system_instruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"parts": [{"text": user_prompt}]}],
                    "generationConfig": {"maxOutputTokens": max_tokens},
                },
            )
            resp.raise_for_status()
            data = resp.json()
            cands = data.get("candidates", [])
            parts = cands[0].get("content", {}).get("parts", []) if cands else []
            text = "".join(str(p.get("text", "")) for p in parts)
            meta = data.get("usageMetadata", {})
            return LLMResult(
                text=text,
                tokens_in=int(meta.get("promptTokenCount", 50)),
                tokens_out=int(meta.get("candidatesTokenCount", 50)),
                provider="gemini",
                model=model,
            )
        finally:
            if should_close:
                client.close()
