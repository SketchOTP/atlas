# Atlas plugins

Each plugin is a **directory** under this folder (or your `ATLAS_PLUGINS_ROOT`) named exactly like `plugin_id`, containing:

- `manifest.json` — see `example_echo/manifest.json`
- Entry module (default `run.py`) exporting the callable named in `manifest.json`

Plugins **run in a subprocess** (`python -m app.plugins.worker_main`). Crashes or infinite loops cannot take down the FastAPI core; use `plugin_run_timeout_seconds` in settings to cap wall time.

Do not put path segments in `entry_file`; only a single `.py` filename in the plugin folder is allowed.
