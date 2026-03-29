"""Persisted AI chat history (SQLite via DataStore)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.ai.schemas import AiHistoryAppendRequest, AiHistoryItemResponse
from app.datastore.store import DataStore
from app.db.session import get_db

router = APIRouter()


@router.get("/history", response_model=list[AiHistoryItemResponse])
async def list_ai_history(
    db: Session = Depends(get_db),
    limit: int = Query(default=100, ge=1, le=500),
    project_id: int | None = Query(default=None),
) -> list[AiHistoryItemResponse]:
    """Return chat messages oldest-first for UI replay."""
    store = DataStore(db)
    rows = store.list_ai_history(limit=limit, project_id=project_id)
    chronological = list(reversed(rows))
    return [AiHistoryItemResponse.model_validate(r) for r in chronological]


@router.post("/history")
async def append_ai_history(
    body: AiHistoryAppendRequest,
    db: Session = Depends(get_db),
) -> dict[str, int | bool]:
    """Append one or more messages in a single transaction."""
    store = DataStore(db)
    tuples = [
        (m.role, m.content, m.model, body.project_id) for m in body.messages
    ]
    saved = store.append_ai_messages_batch(tuples)
    return {"ok": True, "count": len(saved)}
