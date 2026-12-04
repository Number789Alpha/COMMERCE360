"""
SQLAlchemy database engine, session helpers, and read-only enforcement for AI Analyst.
Supports MySQL 8 (production) and SQLite (local/test fallback).
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

import config

Base = declarative_base()

_engines: dict[bool, Engine] = {}


def get_engine(readonly: bool = False) -> Engine:
    """Return a cached SQLAlchemy Engine (read-write or read-only)."""
    if readonly in _engines:
        return _engines[readonly]

    url = config.get_database_url(readonly=readonly)
    connect_args = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    engine = create_engine(
        url,
        pool_pre_ping=True,
        future=True,
        connect_args=connect_args,
    )

    if url.startswith("sqlite") and readonly:
        @event.listens_for(engine, "connect")
        def _set_sqlite_ro(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA query_only = ON;")
            cursor.close()

    _engines[readonly] = engine
    return engine


def reset_engines() -> None:
    """Dispose cached engines (useful when switching DB URL in tests)."""
    for eng in _engines.values():
        eng.dispose()
    _engines.clear()


def get_session_factory(readonly: bool = False) -> sessionmaker:
    return sessionmaker(bind=get_engine(readonly=readonly), autoflush=False, autocommit=False)


@contextmanager
def session_scope(readonly: bool = False) -> Generator[Session, None, None]:
    """Transactional session context manager."""
    factory = get_session_factory(readonly=readonly)
    session = factory()
    try:
        yield session
        if not readonly:
            session.commit()
    except Exception:
        if not readonly:
            session.rollback()
        raise
    finally:
        session.close()


def init_db() -> None:
    """Create all tables defined by ORM models if they do not exist."""
    import backend.models.orm  # noqa: F401
    Base.metadata.create_all(bind=get_engine(readonly=False))


def check_db_connection(readonly: bool = False) -> bool:
    """Verify database connectivity."""
    try:
        with get_engine(readonly=readonly).connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
