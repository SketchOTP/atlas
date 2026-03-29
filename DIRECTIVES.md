# DIRECTIVES — Atlas
# Human-readable task chain. Taskmaster tasks.json is the machine source of truth.
# Sync after every session close.
# Format: D[3-digit number] — never reuse, never delete completed entries.

---

## ✅ Completed

### D001 — Initialize Project Structure and Core Dependencies
- **Taskmaster:** task `1` — `done`
- **Shipped:** `backend/` FastAPI app + Alembic + SQLite path; `frontend/` Vite React TS + Tailwind v4 (dark); `README.md`; repo layout for core / plugins / dashboard.
- **Closed:** 2026-03-29

### D002 — Implement Core Shell Initialization
- **Taskmaster:** task `2` — `done`
- **Shipped:** `CoreShell` (JSON config `data/atlas.config.json`, Alembic `d002` tables `log_entries` / `plugins` / `shell_kv`, LM Studio HTTP probe); `GET /api/core/status`; example `backend/config/atlas.config.example.json`. No `users` table (out of scope: multi-user auth).
- **Closed:** 2026-03-29

### D003 — Design Plugin Engine Architecture
- **Taskmaster:** task `3` — `done`
- **Shipped:** `PluginEngine` + Pydantic protocol (`PluginManifest`, `PluginRunRequest`, `PluginRunResult`, `WorkerResponse`); subprocess worker `app.plugins.worker_main`; `GET /api/plugins/`, `POST /api/plugins/{id}/run`; bundled `backend/plugins/example_echo`; settings `ATLAS_PLUGINS_ROOT`, `ATLAS_PLUGIN_RUN_TIMEOUT_SECONDS`; `app/paths.backend_dir()`.
- **Closed:** 2026-03-29

### D004 — Implement LM Studio AI Client Adapter
- **Taskmaster:** task `4` — `done`
- **Shipped:** `AIClient` (OpenAI-compatible HTTP to LM Studio: non-stream + SSE stream); `POST /api/ai/chat`; config merge from `lm_studio` (`api_key`, `chat_model`, `request_timeout_seconds`); `GET /api/core/status` includes `chat_model`. gRPC not used (LM Studio local API is HTTP).
- **Closed:** 2026-03-29

### D005 — Build Real-Time Data Layer
- **Taskmaster:** task `5` — `done`
- **Shipped:** `WebSocketManager` (`broadcast_model`, `emit_plugin_event`, `emit_ai_delta`, heartbeat loop); Pydantic WS payloads (`system.ping`, `system.status`, `plugin.event`, `ai.delta`, `client.pong`); **`WS /api/ws/stream`**; `app.state.ws_manager`; setting `ATLAS_WS_HEARTBEAT_INTERVAL_SECONDS`.
- **Closed:** 2026-03-29

### D006 — Develop Dashboard UI Engine
- **Taskmaster:** task `6` — `done`
- **Shipped:** Recharts live line chart + radial dial; `DashboardEngine` wired to **`WS /api/ws/stream`** (`useAtlasWebSocket`, `wsTypes`); `getApiOrigin` / `getWsUrl` via `VITE_API_ORIGIN` (`frontend/src/lib/atlasEnv.ts`, `frontend/.env.example`); `App.tsx` shell layout.
- **Closed:** 2026-03-29

### D007 — Implement Plugin Lifecycle Management
- **Taskmaster:** task `7` — `done`
- **Shipped:** Alembic **`d007`** (`plugins.last_health_at`, `last_error`, `updated_at`); `PluginRecord` ORM; `app/db/session.py` (`get_db`, `get_engine`); **`PluginManager`** (`load`, `unload`, `update`, `health_check`); **`GET /api/plugins/`** merges disk manifests with registry; **`POST /api/plugins/{id}/load|unload|update`**, **`GET /api/plugins/{id}/health`**; **`POST .../run`** returns **403** when registry row has `enabled=false`. Backend-only (no frontend / no WebSocket lifecycle events).
- **Closed:** 2026-03-29 (`694cbc1`)

### D008 — Create Local Data Storage Service
- **Taskmaster:** task `8` — `done`
- **Shipped:** Alembic **`d008`**: **`projects`** (seed `default`), **`plugin_configs`** (per-project plugin JSON, distinct from `PluginRecord`), **`ai_history`**, optional **`log_entries.project_id`** FK; ORM **`Project`**, **`PluginConfig`**, **`AIHistory`**; **`LogEntry.project_id`**; **`DataStore`** (`app/datastore/store.py`) — projects, logs, plugin configs, AI history CRUD via injected `Session`. HTTP history routes added in **D009**.
- **Closed:** 2026-03-29 (`e655eb8`)

### D009 — Build AI Chat Interface
- **Taskmaster:** task `9` — `done`
- **Shipped:** **`ChatInterface`** (`frontend/src/features/chat/ChatInterface.tsx`) — SSE streaming **`POST /api/ai/chat`**, loads/saves turns via **`GET /api/ai/history`** + **`POST /api/ai/history`** (`DataStore.append_ai_messages_batch`); client validation (32k chars/user message); **`check_ai_chat_rate_limit`** (2s / IP on **`app.state`**, chat only). **`App.tsx`** two-column layout with dashboard. Schemas: **`AiHistoryAppendRequest`**, **`AiHistoryItemResponse`**.
- **Closed:** 2026-03-29 (`4e1820b`)

### D010 — End-to-End Integration Testing
- **Taskmaster:** task `10` — `done`
- **Shipped:** **`pytest`** integration suite (`backend/tests/`) — isolated temp SQLite via **`ATLAS_DATABASE_URL`** + **`ATLAS_ALEMBIC_URL`** (Alembic **`env.py`** override); **`TestClient`** exercises health, core status, plugin list/run, WebSocket **`system.status`** + **`plugin.event`**, AI chat ( **`AIClient`** monkeypatched — no real LM Studio), chat history HTTP roundtrip. **`pytest.ini`**, **`fix`** SQLite **`d008`** `log_entries` FK via **`batch_alter_table`**; **`DataStore.list_ai_history`** tie-break on **`id`** for stable ordering.
- **Closed:** 2026-03-29 (`537d47d`)

### D011 — Build The Architect plugin — AI project orchestration coordinator
- **Taskmaster:** task `11` — `done`
- **Shipped:** Alembic **`d011`** + ORM **`ArchitectProject`** / **`ArchitectMessage`** in **`app/database/`**; **`APIRouter`** at **`/api/architect`** (CRUD projects, list messages, **`POST .../chat`**) — LM call uses fixed **system** message + single **user** message embedding **full conversation history**, **`temperature` 0.3** via **`AIClient.chat_complete`**; **`frontend/src/plugins/Architect/`** (JSX) + **`App.tsx`** third column; wiring: **`alembic/env.py`**, **`app/models/__init__.py`**, **`main.py`**. Integration test **`test_architect_project_crud_and_chat_mocked`**.
- **Closed:** 2026-03-29 (`1935351`)

---

## 🔄 In Progress

*(none — backlog below)*

---

## 📋 Queued

*(none)*

---

## 💡 Backlog

