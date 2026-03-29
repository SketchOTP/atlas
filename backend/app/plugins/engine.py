"""PluginEngine: discover local plugins and execute them in a subprocess sandbox."""

from __future__ import annotations

import json
import logging
import subprocess
import sys
from pathlib import Path

from pydantic import ValidationError

from app.paths import backend_dir
from app.plugins.manifest import load_manifest
from app.plugins.protocol import PluginManifest, PluginRunRequest, PluginRunResult, WorkerResponse

logger = logging.getLogger(__name__)


class PluginEngine:
    """Scan `plugins_root` and run plugins via `python -m app.plugins.worker_main`."""

    def __init__(self, plugins_root: Path, run_timeout_seconds: float = 30.0) -> None:
        self._root = plugins_root
        self._timeout = run_timeout_seconds

    def _resolved_plugin_dir(self, plugin_id: str) -> Path:
        """Resolve `{plugins_root}/{plugin_id}` and ensure it stays under root."""
        root = self._root.resolve()
        target = (self._root / plugin_id).resolve()
        target.relative_to(root)
        return target

    def discover(self) -> list[PluginManifest]:
        """Return validated manifests for each subdirectory containing manifest.json."""
        if not self._root.is_dir():
            return []
        found: list[PluginManifest] = []
        for child in sorted(self._root.iterdir()):
            if not child.is_dir():
                continue
            manifest_path = child / "manifest.json"
            if not manifest_path.is_file():
                continue
            try:
                manifest = load_manifest(child)
            except (OSError, json.JSONDecodeError, ValidationError) as exc:
                logger.warning("Skip plugin dir %s: %s", child, exc)
                continue
            if manifest.plugin_id != child.name:
                logger.warning(
                    "Skip plugin dir %s: manifest plugin_id %r != folder name",
                    child,
                    manifest.plugin_id,
                )
                continue
            found.append(manifest)
        return found

    def run_plugin(self, plugin_id: str, request: PluginRunRequest) -> PluginRunResult:
        """Spawn isolated worker; plugin exceptions never propagate to the API process."""
        try:
            plugin_dir = self._resolved_plugin_dir(plugin_id)
        except ValueError:
            return PluginRunResult(ok=False, error_message="Invalid plugin path", exit_code=-1)

        if not (plugin_dir / "manifest.json").is_file():
            return PluginRunResult(ok=False, error_message="Unknown plugin", exit_code=-1)

        try:
            manifest = load_manifest(plugin_dir)
        except (OSError, json.JSONDecodeError, ValidationError) as exc:
            return PluginRunResult(ok=False, error_message=f"Invalid manifest: {exc}", exit_code=-1)

        if manifest.plugin_id != plugin_id:
            return PluginRunResult(ok=False, error_message="manifest plugin_id mismatch", exit_code=-1)

        payload = {
            "plugin_path": str(plugin_dir),
            "entry_file": manifest.entry_file,
            "entry_callable": manifest.entry_callable,
            "input": request.input,
        }
        cmd = [sys.executable, "-m", "app.plugins.worker_main"]
        cwd = str(backend_dir())
        try:
            proc = subprocess.run(
                cmd,
                input=json.dumps(payload).encode("utf-8"),
                capture_output=True,
                timeout=self._timeout,
                cwd=cwd,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return PluginRunResult(
                ok=False,
                error_message="Plugin execution timed out",
                timed_out=True,
                exit_code=-1,
            )

        stderr_text = proc.stderr.decode("utf-8", errors="replace")
        stderr_tail = (stderr_text[-4000:] if stderr_text else None) or None
        stdout_raw = proc.stdout.decode("utf-8", errors="replace").strip()

        if not stdout_raw:
            return PluginRunResult(
                ok=False,
                error_message="Empty worker stdout",
                exit_code=proc.returncode,
                stderr_tail=stderr_tail,
            )

        last_line = stdout_raw.splitlines()[-1]
        try:
            data = json.loads(last_line)
            worker = WorkerResponse.model_validate(data)
        except (json.JSONDecodeError, ValidationError) as exc:
            return PluginRunResult(
                ok=False,
                error_message=f"Invalid worker JSON: {exc}",
                exit_code=proc.returncode,
                stderr_tail=stderr_tail,
            )

        if worker.ok:
            return PluginRunResult(
                ok=True,
                output=worker.output,
                exit_code=proc.returncode,
                stderr_tail=stderr_tail,
            )
        return PluginRunResult(
            ok=False,
            error_message=worker.error_message,
            exit_code=proc.returncode,
            stderr_tail=stderr_tail,
        )
