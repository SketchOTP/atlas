"""Liveness route for the API process."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Return a static OK payload when the process is accepting requests."""
    return {"status": "ok"}
