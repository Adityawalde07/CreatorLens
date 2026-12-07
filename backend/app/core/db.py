"""Database engine, session management, and PostgreSQL RLS context helpers."""

from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Shared SQLAlchemy declarative base."""


@lru_cache
def get_engine() -> Engine:
    """Create and cache the SQLAlchemy engine from settings."""
    settings = get_settings()
    connect_args: dict[str, object] = {}
    if settings.DATABASE_URL.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


def get_session_factory() -> sessionmaker[Session]:
    """Return a sessionmaker bound to the configured engine."""
    return sessionmaker(
        bind=get_engine(),
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )


def set_rls_user(db: Session, user_id: str | None) -> None:
    """Set PostgreSQL transaction-local app.current_user_id for Row-Level Security."""
    bind = db.get_bind()
    if bind.dialect.name == "postgresql":
        uid = str(user_id) if user_id else ""
        db.execute(text("SELECT set_config('app.current_user_id', :uid, true)"), {"uid": uid})


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and close it after the request."""
    session_local = get_session_factory()
    db = session_local()
    try:
        yield db
    finally:
        db.close()
