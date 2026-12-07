"""Tests for Token Vault encryption, key_id tracking, and key rotation (C-3, S-03)."""

from __future__ import annotations

from app.modules.auth.service import register_user
from app.modules.integrations.models import ConnectedAccount, OAuthToken
from app.modules.integrations.token_vault import (
    decrypt_token,
    encrypt_token,
    rotate_all_tokens,
)
from cryptography.fernet import Fernet
from sqlalchemy.orm import Session


def test_encrypt_decrypt_and_rotation(db_session: Session) -> None:
    k1 = Fernet.generate_key().decode()
    k2 = Fernet.generate_key().decode()
    ring_v1 = f"k1:{k1}"
    ring_v2 = f"k2:{k2},k1:{k1}"

    user = register_user(
        db_session,
        email="vault@example.com",
        password="StrongTokenKeyPass99",
        display_name="Vault User",
    )
    account = ConnectedAccount(
        user_id=user.id,
        platform="youtube",
        external_id="UC_VAULT",
        scopes=["youtube.readonly"],
        status="active",
        provenance="api",
    )
    db_session.add(account)
    db_session.flush()

    key_id, access_enc = encrypt_token("ya29.super-secret-access", raw_keys=ring_v1)
    _, refresh_enc = encrypt_token("1//super-secret-refresh", raw_keys=ring_v1)
    assert key_id == "k1"
    assert "super-secret" not in access_enc
    assert "super-secret" not in refresh_enc

    row = OAuthToken(
        user_id=user.id,
        account_id=account.id,
        access_enc=access_enc,
        refresh_enc=refresh_enc,
        key_id=key_id,
    )
    db_session.add(row)
    db_session.commit()

    # Decrypt under new ring where k2 is primary and k1 is secondary
    assert decrypt_token(row.key_id, row.access_enc, raw_keys=ring_v2) == "ya29.super-secret-access"

    rotated = rotate_all_tokens(db_session, raw_keys=ring_v2)
    assert rotated == 1
    db_session.commit()
    db_session.refresh(row)

    assert row.key_id == "k2"
    assert decrypt_token(row.key_id, row.access_enc, raw_keys=ring_v2) == "ya29.super-secret-access"
    assert decrypt_token(row.key_id, row.refresh_enc or "", raw_keys=ring_v2) == (
        "1//super-secret-refresh"
    )
