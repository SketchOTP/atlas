"""FastAPI application factory and ASGI entrypoint."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import health


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ensure local data directory exists before serving traffic."""
    _ = app
    data_dir = Path("data")
    data_dir.mkdir(parents=True, exist_ok=True)
    yield


def create_app() -> FastAPI:
    """Build and configure the FastAPI application (no global mutable singletons)."""
    app = FastAPI(title="Atlas", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router, prefix="/api", tags=["health"])
    return app


app = create_app()
