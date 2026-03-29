"""Pydantic contracts for plugin manifests and subprocess IPC."""

from typing import Any

from pydantic import BaseModel, Field, field_validator


class PluginManifest(BaseModel):
    """On-disk contract for `manifest.json` next to plugin code."""

    plugin_id: str = Field(..., min_length=1, max_length=128)
    name: str = Field(..., min_length=1, max_length=256)
    version: str = Field(..., min_length=1, max_length=64)
    entry_file: str = Field(default="run.py", min_length=3, max_length=64)
    entry_callable: str = Field(default="run", min_length=1, max_length=64)

    @field_validator("entry_file")
    @classmethod
    def entry_file_flat_py(cls, value: str) -> str:
        """Disallow path segments so the worker only loads a single file in the plugin folder."""
        if "/" in value or "\\" in value or value.startswith("."):
            raise ValueError("entry_file must be a single filename in the plugin directory")
        if not value.endswith(".py"):
            raise ValueError("entry_file must end with .py")
        return value

    @field_validator("entry_callable")
    @classmethod
    def entry_callable_identifier(cls, value: str) -> str:
        """Require a valid Python identifier for getattr import."""
        if not value.isidentifier():
            raise ValueError("entry_callable must be a valid Python identifier")
        return value


class PluginRunRequest(BaseModel):
    """Input envelope passed into the isolated worker process."""

    input: dict[str, Any] = Field(default_factory=dict)


class PluginRunResult(BaseModel):
    """Normalized outcome from a sandboxed plugin execution."""

    ok: bool
    output: dict[str, Any] | None = None
    error_message: str | None = None
    exit_code: int | None = None
    stderr_tail: str | None = None
    timed_out: bool = False


class WorkerResponse(BaseModel):
    """JSON schema written to stdout by `app.plugins.worker_main`."""

    ok: bool
    output: dict[str, Any] | None = None
    error_message: str | None = None
