"""Cross-database SQLAlchemy column types (PostgreSQL 16 + pgvector, SQLite fallback)."""

from __future__ import annotations

import uuid
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, String
from sqlalchemy.dialects import postgresql
from sqlalchemy.types import TypeDecorator


def new_uuid() -> str:
    """Generate a canonical string UUID4 primary key."""
    return str(uuid.uuid4())


class UUIDStr(TypeDecorator[str]):
    """UUID stored natively on PostgreSQL and as CHAR(36) on SQLite."""

    impl = String(36)
    cache_ok = True

    def load_dialect_impl(self, dialect: Any) -> Any:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(postgresql.UUID(as_uuid=False))
        return dialect.type_descriptor(String(36))


JSONBType = JSON().with_variant(postgresql.JSONB(astext_type=None), "postgresql")
FloatArrayType = JSON().with_variant(postgresql.ARRAY(postgresql.REAL()), "postgresql")
EmbeddingVectorType = JSON().with_variant(Vector(384), "postgresql")
