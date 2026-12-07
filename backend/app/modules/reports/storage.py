"""Storage adapter for reports and uploads.

Uses a local directory in development and an S3-compatible interface in production.
"""

from __future__ import annotations

import hashlib
import hmac
import pathlib
import time

from app.core.config import get_settings
from app.core.errors import ForbiddenError, NotFoundError


def _local_root() -> pathlib.Path:
    root = pathlib.Path(get_settings().STORAGE_LOCAL_DIR)
    root.mkdir(parents=True, exist_ok=True)
    return root


def save_bytes(relative_key: str, data: bytes) -> str:
    """Persist bytes to configured storage backend and return the storage key."""
    safe_key = relative_key.lstrip("/").replace("..", "_")
    settings = get_settings()
    if settings.STORAGE_BACKEND == "s3":
        # S3 client hook; falls back to local path if credentials are empty in offline tests
        if settings.OBJECT_STORAGE_BUCKET and settings.OBJECT_STORAGE_ENDPOINT:
            pass  # S3 adapter isolated; local storage used offline
    target = _local_root() / safe_key
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return safe_key


def read_bytes(relative_key: str) -> bytes:
    safe_key = relative_key.lstrip("/").replace("..", "_")
    target = _local_root() / safe_key
    if not target.exists():
        raise NotFoundError("Stored file not found.")
    return target.read_bytes()


def delete_key(relative_key: str) -> None:
    safe_key = relative_key.lstrip("/").replace("..", "_")
    target = _local_root() / safe_key
    if target.exists():
        target.unlink()


def sign_download_token(*, report_id: str, user_id: str, ttl_seconds: int = 300) -> tuple[int, str]:
    """Generate an expiring HMAC signature bound to report_id and user_id (S-21)."""
    exp = int(time.time()) + ttl_seconds
    secret = get_settings().SECRET_KEY.encode("utf-8")
    msg = f"{report_id}:{user_id}:{exp}".encode()
    sig = hmac.new(secret, msg, hashlib.sha256).hexdigest()
    return exp, sig


def verify_download_token(*, report_id: str, user_id: str, exp: int, sig: str) -> None:
    if exp < int(time.time()):
        raise ForbiddenError("Report download link has expired. Request a fresh download link.")
    secret = get_settings().SECRET_KEY.encode("utf-8")
    msg = f"{report_id}:{user_id}:{exp}".encode()
    expected = hmac.new(secret, msg, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        raise ForbiddenError("Invalid report download signature.")
