"""Isolated subprocess entry: import plugin `run.py` and call the entry callable.

Invoked as: python -m app.plugins.worker_main < stdin JSON
"""

from __future__ import annotations

import importlib.util
import json
import sys
import traceback
from pathlib import Path

from app.plugins.protocol import WorkerResponse


def _load_and_run(plugin_dir: Path, entry_file: str, entry_callable: str, payload: dict) -> WorkerResponse:
    """Import entry_file inside plugin_dir and invoke entry_callable(payload)."""
    script = (plugin_dir / entry_file).resolve()
    if not script.is_file():
        return WorkerResponse(ok=False, error_message=f"Missing entry file: {script}")
    if script.parent != plugin_dir.resolve():
        return WorkerResponse(ok=False, error_message="Entry file must live directly in plugin directory")

    spec = importlib.util.spec_from_file_location("_atlas_plugin_", script)
    if spec is None or spec.loader is None:
        return WorkerResponse(ok=False, error_message="Could not load plugin module spec")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:  # noqa: BLE001 — propagate as structured worker error
        return WorkerResponse(ok=False, error_message=f"Import error: {exc}\n{traceback.format_exc()}")

    fn = getattr(module, entry_callable, None)
    if not callable(fn):
        return WorkerResponse(ok=False, error_message=f"Callable {entry_callable!r} not found")

    try:
        out = fn(payload)
    except Exception as exc:  # noqa: BLE001
        return WorkerResponse(ok=False, error_message=f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}")

    if not isinstance(out, dict):
        return WorkerResponse(ok=False, error_message="Plugin must return a dict")

    return WorkerResponse(ok=True, output=out)


def main() -> int:
    """Read stdin JSON, run plugin, print one JSON line to stdout."""
    try:
        message = json.loads(sys.stdin.read())
    except json.JSONDecodeError as exc:
        sys.stdout.write(
            WorkerResponse(ok=False, error_message=f"Invalid stdin JSON: {exc}").model_dump_json()
        )
        sys.stdout.write("\n")
        return 0

    plugin_path = Path(message["plugin_path"])
    entry_file = message.get("entry_file", "run.py")
    entry_callable = message.get("entry_callable", "run")
    payload = message.get("input") or {}

    result = _load_and_run(plugin_path, entry_file, entry_callable, payload)
    sys.stdout.write(result.model_dump_json())
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
