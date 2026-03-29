"""Pytest fixtures: isolated SQLite + config, TestClient with lifespan."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from starlette.testclient import TestClient

import app.db.session as db_session
from app.config import get_settings


@pytest.fixture
def isolated_app(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Fresh SQLite DB and atlas.config.json; clears settings/engine caches."""
    get_settings.cache_clear()
    db_session.get_engine.cache_clear()
    db_session._session_factory.cache_clear()

    data = tmp_path / "data"
    data.mkdir(parents=True, exist_ok=True)
    db_path = data / "atlas.db"
    db_url = f"sqlite:///{db_path.resolve().as_posix()}"
    monkeypatch.setenv("ATLAS_DATABASE_URL", db_url)
    monkeypatch.setenv("ATLAS_ALEMBIC_URL", db_url)
    cfg_path = data / "atlas.config.json"
    monkeypatch.setenv("ATLAS_ATLAS_CONFIG_PATH", str(cfg_path))
    cfg_path.write_text(
        json.dumps(
            {
                "lm_studio": {
                    "base_url": "http://127.0.0.1:59999/v1",
                    "health_timeout_seconds": 0.05,
                    "api_key": "test",
                    "chat_model": "integration-mock",
                    "request_timeout_seconds": 10.0,
                }
            }
        )
        + "\n",
        encoding="utf-8",
    )

    from app.main import create_app

    app = create_app()
    yield app

    get_settings.cache_clear()
    db_session.get_engine.cache_clear()
    db_session._session_factory.cache_clear()


@pytest.fixture
def client(isolated_app):
    """HTTP/WebSocket client; disables per-IP AI chat cooldown for deterministic tests."""
    with patch("app.api.routes.ai.check_ai_chat_rate_limit", lambda _req: None):
        with TestClient(isolated_app) as c:
            yield c
