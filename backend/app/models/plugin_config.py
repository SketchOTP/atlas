"""Per-project JSON configuration for a plugin id (separate from plugin lifecycle registry)."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PluginConfig(Base):
    """Stores merged settings for one plugin within one project."""

    __tablename__ = "plugin_configs"
    __table_args__ = (UniqueConstraint("project_id", "plugin_id", name="uq_plugin_configs_project_plugin"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(Integer, ForeignKey("projects.id", ondelete="CASCADE"))
    plugin_id: Mapped[str] = mapped_column(String(128))
    config_json: Mapped[str] = mapped_column(Text, default="{}")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        server_default=func.now(),
        onupdate=func.now(),
    )
