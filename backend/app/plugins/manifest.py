"""Load and validate `manifest.json` from a plugin directory."""

import json
from pathlib import Path

from app.plugins.protocol import PluginManifest


def load_manifest(plugin_dir: Path) -> PluginManifest:
    """Parse `manifest.json` under plugin_dir and validate as PluginManifest."""
    path = plugin_dir / "manifest.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    return PluginManifest.model_validate(raw)
