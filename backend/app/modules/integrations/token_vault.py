"""Encrypted OAuth token vault with key_id tracking and key rotation."""

from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.modules.integrations.models import OAuthToken


def parse_key_ring(raw_keys: str | None = None) -> list[tuple[str, Fernet]]:
    """Parse comma-separated `key_id:fernet_key` pairs, newest first."""
    raw = raw_keys if raw_keys is not None else get_settings().TOKEN_ENCRYPTION_KEYS
    ring: list[tuple[str, Fernet]] = []
    for entry in raw.split(","):
        item = entry.strip()
        if not item:
            continue
        if ":" not in item:
            raise ValueError("TOKEN_ENCRYPTION_KEYS entries must have format 'key_id:fernet_key'")
        key_id, key_val = item.split(":", 1)
        ring.append((key_id.strip(), Fernet(key_val.strip().encode("utf-8"))))
    if not ring:
        raise ValueError("At least one encryption key must be configured in TOKEN_ENCRYPTION_KEYS")
    return ring


def encrypt_token(plaintext: str, raw_keys: str | None = None) -> tuple[str, str]:
    """Encrypt a plaintext token with the newest configured key. Returns (key_id, ciphertext)."""
    ring = parse_key_ring(raw_keys)
    key_id, fernet = ring[0]
    ciphertext = fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")
    return key_id, ciphertext


def decrypt_token(key_id: str, ciphertext: str, raw_keys: str | None = None) -> str:
    """Decrypt ciphertext using the matching key_id (or fallback across the ring)."""
    ring = parse_key_ring(raw_keys)
    by_id = dict(ring)
    if key_id in by_id:
        try:
            return by_id[key_id].decrypt(ciphertext.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise AppError("Stored token could not be decrypted.", status_code=500) from exc

    for _, fernet in ring:
        try:
            return fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
        except InvalidToken:
            continue
    raise AppError("No matching encryption key found for stored token.", status_code=500)


def rotate_token_record(
    token_row: OAuthToken,
    raw_keys: str | None = None,
) -> bool:
    """Re-encrypt an OAuthToken row onto the newest key_id if needed. Returns True if rotated."""
    ring = parse_key_ring(raw_keys)
    newest_id, newest_fernet = ring[0]
    if token_row.key_id == newest_id:
        return False

    access_plain = decrypt_token(token_row.key_id, token_row.access_enc, raw_keys)
    token_row.access_enc = newest_fernet.encrypt(access_plain.encode("utf-8")).decode("utf-8")
    if token_row.refresh_enc:
        refresh_plain = decrypt_token(token_row.key_id, token_row.refresh_enc, raw_keys)
        token_row.refresh_enc = newest_fernet.encrypt(refresh_plain.encode("utf-8")).decode("utf-8")
    token_row.key_id = newest_id
    return True


def rotate_all_tokens(db: Session, raw_keys: str | None = None) -> int:
    """Rotate all OAuthToken rows not yet on the newest key_id."""
    ring = parse_key_ring(raw_keys)
    newest_id = ring[0][0]
    rows = list(db.scalars(select(OAuthToken).where(OAuthToken.key_id != newest_id)))
    rotated = 0
    for row in rows:
        if rotate_token_record(row, raw_keys):
            rotated += 1
    if rotated:
        db.flush()
    return rotated
