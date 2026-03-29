"""DataStore: CRUD facade over Project, LogEntry, PluginConfig, and AIHistory."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.ai_history import AIHistory
from app.models.log_entry import LogEntry
from app.models.plugin_config import PluginConfig
from app.models.project import Project

logger = logging.getLogger(__name__)


class DataStore:
    """Owns no global state; callers supply a scoped SQLAlchemy Session."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_default_project(self) -> Project | None:
        """Return the seeded `default` project row if present."""
        return self._session.scalar(select(Project).where(Project.slug == "default"))

    def list_projects(self) -> list[Project]:
        """Return all projects ordered by slug."""
        rows = self._session.scalars(select(Project).order_by(Project.slug)).all()
        return list(rows)

    def get_project_by_slug(self, slug: str) -> Project | None:
        """Load one project by unique slug."""
        return self._session.scalar(select(Project).where(Project.slug == slug))

    def get_project_by_id(self, project_id: int) -> Project | None:
        """Load one project by primary key."""
        return self._session.get(Project, project_id)

    def create_project(
        self,
        slug: str,
        name: str,
        *,
        description: str | None = None,
        meta: dict[str, Any] | None = None,
    ) -> Project:
        """Insert a project; raises IntegrityError on duplicate slug."""
        meta_json = json.dumps(meta) if meta is not None else None
        row = Project(slug=slug, name=name, description=description, meta_json=meta_json)
        self._session.add(row)
        try:
            self._session.commit()
        except IntegrityError:
            self._session.rollback()
            raise
        self._session.refresh(row)
        return row

    def append_log(
        self,
        level: str,
        message: str,
        *,
        source: str = "core",
        project_id: int | None = None,
    ) -> LogEntry:
        """Append one log row (optional project scope)."""
        row = LogEntry(level=level, message=message, source=source, project_id=project_id)
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return row

    def list_logs(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        project_id: int | None = None,
    ) -> list[LogEntry]:
        """List recent logs, newest first, optionally filtered by project."""
        stmt = select(LogEntry)
        if project_id is not None:
            stmt = stmt.where(LogEntry.project_id == project_id)
        stmt = stmt.order_by(LogEntry.created_at.desc()).limit(limit).offset(offset)
        return list(self._session.scalars(stmt).all())

    def get_plugin_config_dict(self, project_id: int, plugin_id: str) -> dict[str, Any]:
        """Return merged JSON config for a plugin in a project, or {} if missing."""
        row = self._session.scalar(
            select(PluginConfig).where(
                PluginConfig.project_id == project_id,
                PluginConfig.plugin_id == plugin_id,
            )
        )
        if row is None or not row.config_json:
            return {}
        try:
            data = json.loads(row.config_json)
            return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            logger.warning("Invalid plugin config JSON for project=%s plugin=%s", project_id, plugin_id)
            return {}

    def set_plugin_config(self, project_id: int, plugin_id: str, data: dict[str, Any]) -> PluginConfig:
        """Replace JSON config for one plugin in one project."""
        raw = json.dumps(data)
        row = self._session.scalar(
            select(PluginConfig).where(
                PluginConfig.project_id == project_id,
                PluginConfig.plugin_id == plugin_id,
            )
        )
        now = datetime.utcnow()
        if row is None:
            row = PluginConfig(project_id=project_id, plugin_id=plugin_id, config_json=raw)
            self._session.add(row)
        else:
            row.config_json = raw
            row.updated_at = now
        self._session.commit()
        self._session.refresh(row)
        return row

    def append_ai_message(
        self,
        role: str,
        content: str,
        *,
        model: str | None = None,
        project_id: int | None = None,
    ) -> AIHistory:
        """Persist one chat message for local history."""
        row = AIHistory(role=role, content=content, model=model, project_id=project_id)
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return row

    def list_ai_history(
        self,
        *,
        limit: int = 50,
        offset: int = 0,
        project_id: int | None = None,
    ) -> list[AIHistory]:
        """List AI messages newest first, optionally scoped to a project."""
        stmt = select(AIHistory)
        if project_id is not None:
            stmt = stmt.where(AIHistory.project_id == project_id)
        stmt = stmt.order_by(
            AIHistory.created_at.desc(),
            AIHistory.id.desc(),
        ).limit(limit).offset(offset)
        return list(self._session.scalars(stmt).all())

    def append_ai_messages_batch(
        self,
        items: list[tuple[str, str, str | None, int | None]],
    ) -> list[AIHistory]:
        """Insert multiple AI history rows in one transaction (role, content, model, project_id)."""
        out: list[AIHistory] = []
        for role, content, model, project_id in items:
            row = AIHistory(role=role, content=content, model=model, project_id=project_id)
            self._session.add(row)
            out.append(row)
        self._session.commit()
        for row in out:
            self._session.refresh(row)
        return out
