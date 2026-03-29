"""Plugin-local persistence modules (tables registered on `Base.metadata` for Alembic)."""

from app.database.architect_models import ArchitectMessage, ArchitectProject

__all__ = ["ArchitectMessage", "ArchitectProject"]
