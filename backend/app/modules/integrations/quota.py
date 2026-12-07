"""Per-platform API quota manager and Redis token bucket (D-5)."""

from __future__ import annotations

import threading
import time
from datetime import UTC, datetime

import redis

from app.core.config import get_settings
from app.core.errors import QuotaExceededError

# Conservative daily defaults; actual YouTube quota must be confirmed in Google Cloud Console.
_DAILY_BUDGETS = {
    "youtube": 10000,
    "instagram": 200,
}

_LOCAL_USAGE: dict[str, int] = {}
_LOCAL_BUCKETS: dict[str, tuple[float, float]] = {}
_LOCK = threading.Lock()


def reset_local_quotas() -> None:
    """Clear in-memory quota counters (for tests)."""
    with _LOCK:
        _LOCAL_USAGE.clear()
        _LOCAL_BUCKETS.clear()


def _day_key(platform: str) -> str:
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    return f"quota:{platform}:{today}"


def consume_quota(platform: str, cost: int = 1, *, budget_override: int | None = None) -> int:
    """Consume `cost` units from the platform's daily budget + token bucket."""
    budget = budget_override if budget_override is not None else _DAILY_BUDGETS.get(platform, 1000)
    settings = get_settings()
    key = _day_key(platform)

    if settings.APP_ENV != "test":
        try:
            client = redis.Redis.from_url(
                settings.REDIS_URL, socket_connect_timeout=0.5, socket_timeout=0.5
            )
            # Token bucket rate limit (max 20 req burst, 5 req/sec refill)
            bucket_key = f"tb:{platform}"
            now = time.time()
            raw = client.hgetall(bucket_key)
            tokens = float(raw.get(b"tokens", 20.0)) if raw else 20.0
            last = float(raw.get(b"last", now)) if raw else now
            tokens = min(20.0, tokens + (now - last) * 5.0)
            if tokens < 1.0:
                client.close()
                raise QuotaExceededError(
                    f"{platform.title()} sync rate limit reached. Retrying later."
                )
            tokens -= 1.0
            client.hset(bucket_key, mapping={"tokens": str(tokens), "last": str(now)})
            client.expire(bucket_key, 3600)

            used = int(client.incrby(key, cost))
            if used == cost:
                client.expire(key, 86400)
            if used > budget:
                client.decrby(key, cost)
                client.close()
                raise QuotaExceededError(
                    f"Daily {platform.title()} API quota limit reached. Sync paused until reset."
                )
            client.close()
            return budget - used
        except QuotaExceededError:
            raise
        except Exception:  # noqa: S110
            pass

    with _LOCK:
        used = _LOCAL_USAGE.get(key, 0)
        if used + cost > budget:
            raise QuotaExceededError(
                f"Daily {platform.title()} API quota limit reached. Sync paused until reset."
            )
        _LOCAL_USAGE[key] = used + cost
        return budget - (used + cost)


def get_remaining_quota(platform: str) -> dict[str, int]:
    budget = _DAILY_BUDGETS.get(platform, 1000)
    key = _day_key(platform)
    used = _LOCAL_USAGE.get(key, 0)
    settings = get_settings()
    if settings.APP_ENV != "test":
        try:
            client = redis.Redis.from_url(
                settings.REDIS_URL, socket_connect_timeout=0.5, socket_timeout=0.5
            )
            val = client.get(key)
            client.close()
            if val is not None:
                used = int(val)
        except Exception:  # noqa: S110
            pass
    return {"budget": budget, "used": used, "remaining": max(0, budget - used)}
