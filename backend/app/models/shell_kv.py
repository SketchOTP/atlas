"""Key-value store for local shell preferences (not multi-user auth)."""

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ShellKv(Base):
    """Arbitrary string keys with optional text values (e.g. display name)."""

    __tablename__ = "shell_kv"

    key: Mapped[str] = mapped_column(String(256), primary_key=True)
    value: Mapped[str | None] = mapped_column(Text, nullable=True)
