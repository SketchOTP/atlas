"""Filesystem anchors for the backend package."""

from pathlib import Path


def backend_dir() -> Path:
    """Return the directory that contains `app/` and `alembic.ini`."""
    return Path(__file__).resolve().parent.parent
