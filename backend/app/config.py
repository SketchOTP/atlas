"""Application settings loaded from environment (ATLAS_*)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the Atlas API process."""

    model_config = SettingsConfigDict(
        env_prefix="ATLAS_",
        env_file=".env",
        extra="ignore",
    )

    database_url: str = "sqlite:///./data/atlas.db"
    atlas_config_path: str = "data/atlas.config.json"
    atlas_plugins_root: str = "plugins"
    plugin_run_timeout_seconds: float = 30.0
    ws_heartbeat_interval_seconds: float = 30.0


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance for dependency injection and Alembic."""
    return Settings()
