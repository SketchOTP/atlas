"""Architect plugin HTTP API: orchestration projects, messages, LM Studio (temperature 0.3)."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.client import AIClient
from app.database.architect_models import ArchitectMessage, ArchitectProject
from app.db.session import get_db

logger = logging.getLogger(__name__)

router = APIRouter()

# Prompt construction (D011): fixed system + single user message containing full history; LM at 0.3.
ARCHITECT_SYSTEM_MESSAGE = (
    "You are the Architect, Atlas's local project orchestration coordinator. "
    "You help the user plan, decompose, and track work for one project at a time. "
    "Base answers only on the conversation history supplied in the user message. "
    "Be concise and actionable. Do not claim access to the internet, cloud services, "
    "or any data outside this local session."
)

ARCHITECT_LM_TEMPERATURE = 0.3


def _ai_client(request: Request) -> AIClient:
    """Return the lifespan-bound AIClient or 503 if missing."""
    client = getattr(request.app.state, "ai_client", None)
    if client is None:
        raise HTTPException(status_code=503, detail="AI client not initialized")
    return client


def _build_architect_user_message(rows: list[ArchitectMessage]) -> str:
    """Build one user message that embeds the full conversation chronologically."""
    blocks: list[str] = []
    for m in rows:
        label = m.role.strip().upper() if m.role else "UNKNOWN"
        blocks.append(f"{label}: {m.content}")
    body = "\n\n".join(blocks)
    return (
        "Full conversation history for this project (chronological order):\n\n"
        f"{body}\n\n"
        "Respond as the Architect to the final user turn above."
    )


# --- Pydantic ---


class ArchitectProjectCreate(BaseModel):
    """Body to create an Architect project."""

    name: str = Field(..., min_length=1, max_length=256)
    description: str | None = Field(default=None, max_length=16_384)


class ArchitectProjectUpdate(BaseModel):
    """Partial update for an Architect project."""

    name: str | None = Field(default=None, min_length=1, max_length=256)
    description: str | None = None
    meta_json: str | None = None


class ArchitectProjectOut(BaseModel):
    """Architect project row for JSON responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    meta_json: str | None
    created_at: datetime
    updated_at: datetime


class ArchitectMessageOut(BaseModel):
    """Architect message row for JSON responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    role: str
    content: str
    model: str | None
    created_at: datetime


class ArchitectChatRequest(BaseModel):
    """User turn to append and run the Architect LM pass."""

    content: str = Field(..., min_length=1, max_length=32_000)
    model: str | None = Field(default=None, max_length=128)


class ArchitectChatResponse(BaseModel):
    """Assistant reply after persistence."""

    content: str
    model: str


# --- Routes ---


@router.get("/projects", response_model=list[ArchitectProjectOut])
def list_architect_projects(
    db: Annotated[Session, Depends(get_db)],
) -> list[ArchitectProject]:
    """List Architect projects newest first."""
    stmt = select(ArchitectProject).order_by(ArchitectProject.id.desc())
    return list(db.scalars(stmt).all())


@router.post("/projects", response_model=ArchitectProjectOut)
def create_architect_project(
    body: ArchitectProjectCreate,
    db: Annotated[Session, Depends(get_db)],
) -> ArchitectProject:
    """Create a new Architect project."""
    row = ArchitectProject(name=body.name.strip(), description=body.description)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/projects/{project_id}", response_model=ArchitectProjectOut)
def get_architect_project(
    project_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> ArchitectProject:
    """Return one Architect project or 404."""
    row = db.get(ArchitectProject, project_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return row


@router.patch("/projects/{project_id}", response_model=ArchitectProjectOut)
def update_architect_project(
    project_id: int,
    body: ArchitectProjectUpdate,
    db: Annotated[Session, Depends(get_db)],
) -> ArchitectProject:
    """Update name, description, and/or meta_json."""
    row = db.get(ArchitectProject, project_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Project not found")
    if body.name is not None:
        row.name = body.name.strip()
    if body.description is not None:
        row.description = body.description
    if body.meta_json is not None:
        row.meta_json = body.meta_json
    db.commit()
    db.refresh(row)
    return row


@router.delete("/projects/{project_id}")
def delete_architect_project(
    project_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, bool]:
    """Delete a project and its messages (CASCADE)."""
    row = db.get(ArchitectProject, project_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.get("/projects/{project_id}/messages", response_model=list[ArchitectMessageOut])
def list_architect_messages(
    project_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> list[ArchitectMessage]:
    """List messages for a project oldest first."""
    proj = db.get(ArchitectProject, project_id)
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found")
    stmt = (
        select(ArchitectMessage)
        .where(ArchitectMessage.project_id == project_id)
        .order_by(ArchitectMessage.id.asc())
    )
    return list(db.scalars(stmt).all())


@router.post("/projects/{project_id}/chat", response_model=ArchitectChatResponse)
async def architect_chat(
    project_id: int,
    body: ArchitectChatRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> ArchitectChatResponse:
    """Append user message, call LM Studio (system + full history user message, T=0.3), append assistant."""
    proj = db.get(ArchitectProject, project_id)
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found")

    user_row = ArchitectMessage(
        project_id=project_id,
        role="user",
        content=body.content.strip(),
    )
    db.add(user_row)
    db.commit()

    stmt = (
        select(ArchitectMessage)
        .where(ArchitectMessage.project_id == project_id)
        .order_by(ArchitectMessage.id.asc())
    )
    history = list(db.scalars(stmt).all())

    user_lm_content = _build_architect_user_message(history)
    lm_messages: list[dict[str, str]] = [
        {"role": "system", "content": ARCHITECT_SYSTEM_MESSAGE},
        {"role": "user", "content": user_lm_content},
    ]

    ai = _ai_client(request)
    try:
        assistant_text, model_used = await ai.chat_complete(
            lm_messages,
            model=body.model,
            temperature=ARCHITECT_LM_TEMPERATURE,
        )
    except httpx.HTTPStatusError as exc:
        logger.warning("Architect LM HTTP error: %s", exc.response.status_code)
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=exc.response.text[:4000],
        ) from exc
    except (ValueError, httpx.HTTPError) as exc:
        logger.warning("Architect LM error: %s", exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    asst_row = ArchitectMessage(
        project_id=project_id,
        role="assistant",
        content=assistant_text,
        model=model_used,
    )
    db.add(asst_row)
    db.commit()

    return ArchitectChatResponse(content=assistant_text, model=model_used)
