"""Core shell bootstrap: JSON config, DB migrations, LM Studio reachability."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import httpx
from alembic import command
from alembic.config import Config

from app.config import Settings

logger = logging.getLogger(__name__)

# Written when no file exists yet (local-only defaults).
_DEFAULT_ATLAS_FILE_CONFIG: dict[str, Any] = {
    "lm_studio": {
        "base_url": "http://127.0.0.1:1234/v1",
        "health_timeout_seconds": 2.0,
    }
}


def _backend_root() -> Path:
    """Resolve the backend package root (directory containing alembic.ini)."""
    return Path(__file__).resolve().parents[2]


class CoreShell:
    """Bootstraps Atlas: file config, Alembic migrations, optional LM Studio probe."""

    def __init__(self, settings: Settings, config_path: Path) -> None:
        self._settings = settings
        self._config_path = config_path
        self._file_config: dict[str, Any] = {}

    def ensure_data_dir(self) -> None:
        """Create the SQLite data directory if it is missing."""
        self._config_path.parent.mkdir(parents=True, exist_ok=True)

    def load_file_config(self) -> dict[str, Any]:
        """Load or create `atlas.config.json` and return the parsed object."""
        if not self._config_path.exists():
            self._config_path.write_text(
                json.dumps(_DEFAULT_ATLAS_FILE_CONFIG, indent=2) + "\n",
                encoding="utf-8",
            )
            logger.info("Wrote default Atlas file config to %s", self._config_path)
        raw = self._config_path.read_text(encoding="utf-8")
        self._file_config = json.loads(raw)
        return self._file_config

    def apply_migrations(self) -> None:
        """Run Alembic upgrade to head using alembic.ini next to the app package."""
        backend_dir = _backend_root()
        ini = backend_dir / "alembic.ini"
        cfg = Config(str(ini))
        cfg.set_main_option("script_location", str(backend_dir / "alembic"))
        command.upgrade(cfg, "head")

    async def probe_lm_studio(self) -> bool:
        """GET `{base_url}/models`; return True only on HTTP 200 (never raises)."""
        lm = self._file_config.get("lm_studio") or {}
        base = str(lm.get("base_url") or _DEFAULT_ATLAS_FILE_CONFIG["lm_studio"]["base_url"])
        timeout = float(
            lm.get("health_timeout_seconds")
            or _DEFAULT_ATLAS_FILE_CONFIG["lm_studio"]["health_timeout_seconds"]
        )
        url = base.rstrip("/") + "/models"
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.get(url)
                ok = response.status_code == 200
                if not ok:
                    logger.warning("LM Studio probe %s returned %s", url, response.status_code)
                return ok
        except (httpx.HTTPError, OSError) as exc:
            logger.warning("LM Studio probe failed: %s", exc)
            return False

    @property
    def config_path(self) -> Path:
        """Path to the JSON file loaded by load_file_config."""
        return self._config_path

    @property
    def file_config(self) -> dict[str, Any]:
        """Last loaded JSON config (empty until load_file_config runs)."""
        return self._file_config
