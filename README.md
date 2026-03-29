# Atlas

Local plugin-based web dashboard for monitoring and controlling projects, devices, and AI workflows — powered by LM Studio with real-time charts, dials, and graphs.

## Prerequisites

- Python 3.11+
- Node.js 20+ (for the Vite frontend)

## Backend (FastAPI)

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

- API: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- Health: [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)

### Integration tests (pytest)

From `backend/` after `pip install -r requirements.txt`:

```bash
pytest
```

Uses a **temporary** SQLite file and config (via `ATLAS_DATABASE_URL`, `ATLAS_ALEMBIC_URL`, `ATLAS_ATLAS_CONFIG_PATH` in the test fixtures). **LM Studio is not required** — chat tests monkeypatch `AIClient`. Covers Definition-of-Done wiring: core status, plugin discovery/run, WebSocket `plugin.event`, chat + history HTTP.

Optional: copy `.env.example` to `backend/.env` and set `ATLAS_DATABASE_URL` / `ATLAS_CONFIG_PATH` if you need non-default paths.

On first startup the API creates `backend/data/atlas.config.json` (see `backend/config/atlas.config.example.json`). It probes LM Studio at `GET {base_url}/models` and exposes **`GET /api/core/status`** with `lm_studio_reachable`. The process still starts if LM Studio is down.

Core SQLite tables: `log_entries`, `plugins`, `shell_kv` (local key-value — not multi-user auth). After migration **`d008`**: `projects` (includes seeded `default`), `plugin_configs`, `ai_history`, and optional `log_entries.project_id`.

### Local data (`DataStore`)

- **`app.datastore.DataStore`** — pass a SQLAlchemy `Session` (same engine as the API). Methods cover **projects** (list/get/create, plus `get_default_project`), **logs** (`append_log`, `list_logs` with optional `project_id`), **plugin configs** per project+`plugin_id` (`get_plugin_config_dict`, `set_plugin_config`), and **AI history** (`append_ai_message`, `list_ai_history`, `append_ai_messages_batch`). Chat persistence is also exposed over HTTP as **`GET` / `POST /api/ai/history`** (see LM Studio section). All SQLite-local.

### Plugins (subprocess sandbox)

- Root directory: `backend/plugins/` by default, or override with `ATLAS_PLUGINS_ROOT` (relative to `backend/`).
- **`GET /api/plugins/`** — list manifests from disk merged with SQLite registry fields (`enabled`, `last_health_at`, `last_error`; no row ⇒ `enabled` treated as on).
- **`POST /api/plugins/{plugin_id}/load`** — validate manifest, upsert registry with `enabled=true`.
- **`POST /api/plugins/{plugin_id}/unload`** — set `enabled=false` (404 if never registered).
- **`POST /api/plugins/{plugin_id}/update`** — re-read manifest; refresh stored metadata in `config_json`.
- **`GET /api/plugins/{plugin_id}/health`** — cheap manifest check; updates `last_health_at` / `last_error` when a registry row exists.
- **`POST /api/plugins/{plugin_id}/run`** — JSON body `{ "input": { ... } }`; runs `python -m app.plugins.worker_main` so plugin code cannot crash the API process. Returns **403** if the plugin is unloaded in the registry. Timeout: `ATLAS_PLUGIN_RUN_TIMEOUT_SECONDS` (default 30).
- Bundled sample: `backend/plugins/example_echo/`. See `backend/plugins/README.md`.

### LM Studio chat (AI adapter)

- Configure `lm_studio` in `data/atlas.config.json` (`api_key`, `chat_model`, `request_timeout_seconds` — see `backend/config/atlas.config.example.json`).
- **`POST /api/ai/chat`** — JSON `{"messages":[{"role":"user","content":"Hello"}],"stream":false}` → `{"content":"...","model":"..."}`. Per-client-IP cooldown (~2s) on this route to blunt accidental spam.
- Same endpoint with **`"stream": true`** returns **`text/event-stream`** SSE lines `data: {"content":"..."}` then `data: [DONE]`.
- **`GET /api/ai/history`** — query `limit` (1–500), optional `project_id`; returns messages **oldest-first** for UI replay (backed by `ai_history`).
- **`POST /api/ai/history`** — JSON `{"messages":[{"role":"user"|"assistant"|"system","content":"..."}],"project_id":null}` batch-append (used by the Vite **ChatInterface** after each streamed turn).
- **`GET /api/core/status`** includes `chat_model` after startup.

### WebSocket (real-time)

- **`WS /api/ws/stream`** — after connect, server sends **`system.status`** (`lm_studio_reachable`, `chat_model`), then periodic **`system.ping`** (interval `ATLAS_WS_HEARTBEAT_INTERVAL_SECONDS`, default 30s).
- Outbound kinds: `system.ping`, `system.status`, `plugin.event`, `ai.delta` (use `WebSocketManager.emit_*` from the app process).
- Client → server: JSON `{"kind":"client.pong","ts":...}` (optional).
- From the Vite app: use **`getWsUrl()`** in `frontend/src/lib/atlasEnv.ts` (builds `ws://` / `wss://` from the same origin as the REST API). Override the API origin with **`VITE_API_ORIGIN`** (see `frontend/.env.example`; default in code is `http://127.0.0.1:8000`).

## Frontend (Vite + React + TypeScript)

```bash
cd frontend
npm install
cp .env.example .env   # optional — set VITE_API_ORIGIN if the API is not on 127.0.0.1:8000
npm run dev
```

- UI: [http://127.0.0.1:5173](http://127.0.0.1:5173)

The API allows CORS from the Vite dev origin above.

### Dashboard engine

- **`DashboardEngine`** (`frontend/src/features/dashboard/`) connects to **`/api/ws/stream`**, appends chart points on each **`system.ping`**, and updates the metric dial when **`plugin.event`** includes a numeric **`data.value`**. **Send pong** emits **`client.pong`** for manual testing.

## Layout

| Path | Role |
|------|------|
| `backend/app/core/` | Core shell (later directives) |
| `backend/app/ai/` | LM Studio `AIClient` (chat + stream) |
| `backend/app/realtime/` | `WebSocketManager` + push message schemas |
| `backend/app/datastore/` | `DataStore` local CRUD (projects, logs, plugin configs, AI history) |
| `backend/app/plugins/` | Plugin engine (`PluginEngine`, `PluginManager`, worker IPC) |
| `backend/plugins/` | On-disk plugin folders + `example_echo` |
| `backend/tests/` | Pytest integration suite (`pytest` from `backend/`) |
| `backend/app/api/` | HTTP routers |
| `frontend/src/features/chat/` | **`ChatInterface`** (SSE chat + SQLite history) |
| `frontend/src/features/dashboard/` | Dashboard UI (`DashboardEngine`, Recharts, WebSocket hook) |
| `frontend/src/lib/atlasEnv.ts` | `VITE_API_ORIGIN`, `getWsUrl()` for the stream |
| `frontend/src/lib/realtime.ts` | Thin `openDashboardSocket(url)` helper |

## Governance

Task list: `.taskmaster/tasks/tasks.json` — see `DIRECTIVES.md` for the human-readable chain.
