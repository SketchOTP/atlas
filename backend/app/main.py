"""FastAPI application factory and ASGI entrypoint."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.ai.client import AIClient
from app.api.routes import ai, core_status, health, plugins
from app.config import get_settings
from app.core.shell import CoreShell
from app.paths import backend_dir
from app.plugins.engine import PluginEngine


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run CoreShell bootstrap then serve traffic (state lives on app.state only)."""
    settings = get_settings()
    config_path = Path(settings.atlas_config_path)
    shell = CoreShell(settings=settings, config_path=config_path)
    shell.ensure_data_dir()
    shell.load_file_config()
    shell.apply_migrations()
    app.state.core_shell = shell
    app.state.lm_studio_reachable = await shell.probe_lm_studio()
    plugins_root = backend_dir() / settings.atlas_plugins_root
    plugins_root.mkdir(parents=True, exist_ok=True)
    app.state.plugin_engine = PluginEngine(
        plugins_root,
        run_timeout_seconds=settings.plugin_run_timeout_seconds,
    )
    app.state.ai_client = AIClient.from_merged_lm_config(shell.file_config.get("lm_studio"))
    yield


def create_app() -> FastAPI:
    """Build and configure the FastAPI application (no global mutable singletons)."""
    app = FastAPI(title="Atlas", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router, prefix="/api", tags=["health"])
    app.include_router(core_status.router, prefix="/api/core", tags=["core"])
    app.include_router(plugins.router, prefix="/api/plugins", tags=["plugins"])
    app.include_router(ai.router, prefix="/api/ai", tags=["ai"])
    return app


app = create_app()
