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

---

## 🔄 In Progress

*(none — pick up D004 when ready)*

---

## 📋 Queued

| Directive | Taskmaster | Title |
|-----------|------------|--------|
| D004 | 4 | Implement LM Studio AI Client Adapter |
| D005 | 5 | Build Real-Time Data Layer |
| D006 | 6 | Develop Dashboard UI Engine |
| D007 | 7 | Implement Plugin Lifecycle Management |
| D008 | 8 | Create Local Data Storage Service |
| D009 | 9 | Build AI Chat Interface |
| D010 | 10 | End-to-End Integration Testing |

---

## 💡 Backlog

