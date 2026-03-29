"""SQLAlchemy engine and request-scoped session factory for SQLite."""

from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings


@lru_cache
def get_engine():
    """Return a process-wide Engine (SQLite-friendly thread settings)."""
    settings = get_settings()
    url = settings.database_url
    connect_args: dict[str, object] = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_engine(url, connect_args=connect_args)


@lru_cache
def _session_factory() -> sessionmaker[Session]:
    """Bind sessionmaker to the cached engine."""
    return sessionmaker(autocommit=False, autoflush=False, bind=get_engine())


def get_db() -> Generator[Session, None, None]:
    """Yield one Session per request; close after the response."""
    db = _session_factory()()
    try:
        yield db
    finally:
        db.close()
