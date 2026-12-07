"""SQLAlchemy engine and session management for M1 (T04)."""

from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Declarative base class for all SQLAlchemy ORM models."""


def create_engine_from_url(database_url: str) -> Engine:
    """Create a SQLAlchemy engine, configuring SQLite thread safety when needed."""
    connect_args: dict[str, object] = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_engine(database_url, connect_args=connect_args, future=True)


@lru_cache
def get_engine() -> Engine:
    """Return the cached application SQLAlchemy engine."""
    return create_engine_from_url(get_settings().database_url)


def get_session_factory(engine: Engine | None = None) -> sessionmaker[Session]:
    """Build a session factory bound to the given (or default) engine."""
    target_engine = engine if engine is not None else get_engine()
    return sessionmaker(
        bind=target_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )


def init_db(engine: Engine | None = None) -> None:
    """Create all database tables if they do not exist."""
    from app.db import models as _models  # noqa: F401

    target_engine = engine if engine is not None else get_engine()
    Base.metadata.create_all(bind=target_engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session per request."""
    session_factory = get_session_factory()
    db = session_factory()
    try:
        yield db
    finally:
        db.close()
