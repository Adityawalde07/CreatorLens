"""Per-IP and per-user sliding-window rate limiter (Redis with in-memory fallback)."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

import redis
from fastapi import Request

from app.core.config import get_settings
from app.core.errors import RateLimitError

_IN_MEMORY_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
_LOCK = threading.Lock()


def _parse_limit(spec: str) -> tuple[int, int]:
    count_str, period_str = spec.strip().split("/", 1)
    count = int(count_str)
    period_map = {"second": 1, "minute": 60, "hour": 3600, "day": 86400}
    period = period_map.get(period_str.lower(), 60)
    return count, period


def reset_in_memory_rate_limits() -> None:
    """Clear in-memory rate limit buckets (used in tests)."""
    with _LOCK:
        _IN_MEMORY_BUCKETS.clear()


def check_rate_limit(key: str, limit_spec: str) -> None:
    """Raise RateLimitError if the key exceeds limit_spec within its sliding window."""
    limit, window_s = _parse_limit(limit_spec)
    now = time.time()
    settings = get_settings()

    if settings.APP_ENV not in ("test",):
        try:
            client = redis.Redis.from_url(
                settings.REDIS_URL, socket_connect_timeout=0.5, socket_timeout=0.5
            )
            redis_key = f"rl:{key}:{int(now // window_s)}"
            current = int(client.incr(redis_key))
            if current == 1:
                client.expire(redis_key, window_s)
            client.close()
            if current > limit:
                raise RateLimitError("Too many requests. Please slow down and try again shortly.")
            return
        except RateLimitError:
            raise
        except Exception:  # noqa: S110
            pass  # Fall back to in-memory bucket when Redis is unavailable locally

    with _LOCK:
        bucket = _IN_MEMORY_BUCKETS[key]
        cutoff = now - window_s
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            raise RateLimitError("Too many requests. Please slow down and try again shortly.")
        bucket.append(now)


def rate_limit_auth_dependency(request: Request) -> None:
    """FastAPI dependency enforcing strict rate limits on auth endpoints."""
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    check_rate_limit(f"auth:{client_ip}:{request.url.path}", settings.RATE_LIMIT_AUTH)


def rate_limit_default_dependency(request: Request) -> None:
    """FastAPI dependency enforcing default per-IP rate limits."""
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    check_rate_limit(f"api:{client_ip}", settings.RATE_LIMIT_DEFAULT)
