"""Plugin engine: subprocess sandbox, manifests, and run contracts."""

from app.plugins.engine import PluginEngine
from app.plugins.manager import PluginManager
from app.plugins.protocol import PluginManifest, PluginRunRequest, PluginRunResult

__all__ = [
    "PluginEngine",
    "PluginManager",
    "PluginManifest",
    "PluginRunRequest",
    "PluginRunResult",
]
