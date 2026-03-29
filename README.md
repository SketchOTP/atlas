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

Optional: copy `.env.example` to `backend/.env` and set `ATLAS_DATABASE_URL` if you need a non-default SQLite path.

## Frontend (Vite + React + TypeScript)

```bash
cd frontend
npm install
npm run dev
```

- UI: [http://127.0.0.1:5173](http://127.0.0.1:5173)

The API allows CORS from the Vite dev origin above.

## Layout

| Path | Role |
|------|------|
| `backend/app/core/` | Core shell (later directives) |
| `backend/app/plugins/` | Plugin engine hooks |
| `backend/app/api/` | HTTP routers |
| `frontend/src/features/dashboard/` | Dashboard UI modules |
| `frontend/src/lib/realtime.ts` | WebSocket helper stub |

## Governance

Task list: `.taskmaster/tasks/tasks.json` — see `DIRECTIVES.md` for the human-readable chain.
