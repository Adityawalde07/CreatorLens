"""Structured logging setup with mandatory secret and PII scrubbing."""

from __future__ import annotations

import logging
import re
from collections.abc import MutableMapping
from typing import Any, cast

import structlog

_SENSITIVE_KEY_PARTS = (
    "token",
    "password",
    "secret",
    "authorization",
    "cookie",
    "api_key",
    "apikey",
    "reset_link",
    "totp",
    "recovery_code",
    "access_enc",
    "refresh_enc",
)
_EMAIL_RE = re.compile(r"([a-zA-Z0-9_.+-]{1,3})[a-zA-Z0-9_.+-]*@([a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)")


def _mask_string(value: str) -> str:
    return _EMAIL_RE.sub(r"\1***@\2", value)


def scrub_sensitive_data(value: Any, key_hint: str = "") -> Any:
    """Recursively redact sensitive fields and mask full email addresses."""
    lowered = key_hint.lower()
    if any(part in lowered for part in _SENSITIVE_KEY_PARTS):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {k: scrub_sensitive_data(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [scrub_sensitive_data(item, key_hint) for item in value]
    if isinstance(value, str):
        return _mask_string(value)
    return value


def _scrub_processor(
    _logger: Any,
    _method_name: str,
    event_dict: MutableMapping[str, Any],
) -> MutableMapping[str, Any]:
    return {k: scrub_sensitive_data(v, k) for k, v in event_dict.items()}


def configure_logging(log_level: str = "INFO") -> None:
    """Configure structlog JSON formatting and standard logging bridge."""
    level = getattr(logging, log_level.upper(), logging.INFO)
    logging.basicConfig(level=level, format="%(message)s")
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.add_log_level,
            _scrub_processor,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger."""
    return cast(structlog.stdlib.BoundLogger, structlog.get_logger(name))
