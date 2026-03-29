"""PluginManager: registry lifecycle (load/unload/update/health) over SQLite + disk."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.plugin_record import PluginRecord
from app.plugins.engine import PluginEngine
from app.plugins.manifest import load_manifest
from app.plugins.protocol import PluginManifest

logger = logging.getLogger(__name__)


class PluginManager:
    """Coordinates `PluginRecord` rows with on-disk manifests and `PluginEngine`."""

    def __init__(self, engine: PluginEngine) -> None:
        self._engine = engine

    def _plugin_dir(self, plugin_id: str):
        """Return resolved plugin directory or None if path is invalid."""
        try:
            return self._engine._resolved_plugin_dir(plugin_id)
        except ValueError:
            return None

    def _require_manifest(self, plugin_id: str) -> tuple[Any, PluginManifest]:
        """Resolve plugin dir and load a manifest; raise ValueError on failure."""
        plugin_dir = self._plugin_dir(plugin_id)
        if plugin_dir is None:
            raise ValueError("Invalid plugin id")
        if not plugin_dir.is_dir():
            raise ValueError("Plugin directory not found")
        manifest_path = plugin_dir / "manifest.json"
        if not manifest_path.is_file():
            raise ValueError("manifest.json missing")
        try:
            manifest = load_manifest(plugin_dir)
        except (OSError, json.JSONDecodeError, ValidationError) as exc:
            raise ValueError(f"Invalid manifest: {exc}") from exc
        if manifest.plugin_id != plugin_id:
            raise ValueError("manifest plugin_id does not match folder")
        return plugin_dir, manifest

    def load(self, session: Session, plugin_id: str) -> PluginRecord:
        """Validate plugin on disk and upsert registry row with enabled=True."""
        self._require_manifest(plugin_id)
        now = datetime.utcnow()
        rec = session.scalar(select(PluginRecord).where(PluginRecord.plugin_id == plugin_id))
        if rec is None:
            rec = PluginRecord(plugin_id=plugin_id, enabled=True, updated_at=now)
            session.add(rec)
        else:
            rec.enabled = True
            rec.updated_at = now
        session.commit()
        session.refresh(rec)
        return rec

    def unload(self, session: Session, plugin_id: str) -> PluginRecord:
        """Set enabled=False on an existing registry row."""
        rec = session.scalar(select(PluginRecord).where(PluginRecord.plugin_id == plugin_id))
        if rec is None:
            raise LookupError("Plugin is not registered; nothing to unload")
        rec.enabled = False
        rec.updated_at = datetime.utcnow()
        session.commit()
        session.refresh(rec)
        return rec

    def update(self, session: Session, plugin_id: str) -> PluginRecord:
        """Re-read manifest from disk and refresh stored metadata in config_json."""
        _, manifest = self._require_manifest(plugin_id)
        rec = session.scalar(select(PluginRecord).where(PluginRecord.plugin_id == plugin_id))
        if rec is None:
            rec = PluginRecord(plugin_id=plugin_id, enabled=True)
            session.add(rec)
        cfg: dict[str, Any] = {}
        if rec.config_json:
            try:
                cfg = json.loads(rec.config_json)
            except json.JSONDecodeError:
                logger.warning("Replacing invalid config_json for plugin %s", plugin_id)
                cfg = {}
        cfg["manifest_version"] = manifest.version
        cfg["manifest_name"] = manifest.name
        rec.config_json = json.dumps(cfg)
        rec.last_error = None
        rec.updated_at = datetime.utcnow()
        session.commit()
        session.refresh(rec)
        return rec

    def health_check(self, session: Session, plugin_id: str) -> dict[str, Any]:
        """Cheap disk+manifest check; persist last_health_at / last_error when a row exists."""
        now = datetime.utcnow()
        rec = session.scalar(select(PluginRecord).where(PluginRecord.plugin_id == plugin_id))
        plugin_dir = self._plugin_dir(plugin_id)

        def persist(ok: bool, error: str | None) -> None:
            if rec is None:
                return
            rec.last_health_at = now
            rec.last_error = None if ok else error
            session.commit()

        if plugin_dir is None or not plugin_dir.is_dir():
            msg = "Plugin directory missing"
            persist(False, msg)
            return {
                "ok": False,
                "plugin_id": plugin_id,
                "error": msg,
                "enabled": rec.enabled if rec else True,
            }

        try:
            manifest = load_manifest(plugin_dir)
        except (OSError, json.JSONDecodeError, ValidationError) as exc:
            err = f"Invalid manifest: {exc}"
            persist(False, err)
            return {
                "ok": False,
                "plugin_id": plugin_id,
                "error": err,
                "enabled": rec.enabled if rec else True,
            }

        persist(True, None)
        enabled = rec.enabled if rec is not None else True
        return {
            "ok": True,
            "plugin_id": plugin_id,
            "enabled": enabled,
            "manifest": manifest.model_dump(),
        }
