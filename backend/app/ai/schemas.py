"""Request/response shapes for the local AI HTTP API."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChatMessage(BaseModel):
    """One chat message in OpenAI-compatible form."""

    role: Literal["system", "user", "assistant", "tool"]
    content: str = Field(..., min_length=0, max_length=1_000_000)


class AiChatRequest(BaseModel):
    """Chat completion request; `stream` uses SSE from LM Studio."""

    messages: list[ChatMessage] = Field(..., min_length=1)
    model: str | None = Field(
        default=None,
        description="Override `chat_model` from atlas.config.json when set.",
    )
    stream: bool = Field(default=False, description="If true, response is text/event-stream SSE.")


class AiChatResponse(BaseModel):
    """Non-streaming assistant text."""

    content: str
    model: str


class AiHistoryEntryCreate(BaseModel):
    """One row to append to local AI history."""

    role: Literal["user", "assistant", "system"] = Field(..., description="Chat role for storage.")
    content: str = Field(..., min_length=1, max_length=1_000_000)
    model: str | None = Field(default=None, max_length=128)


class AiHistoryAppendRequest(BaseModel):
    """Batch-append messages to SQLite via DataStore."""

    project_id: int | None = Field(default=None, description="Optional project scope (FK to projects).")
    messages: list[AiHistoryEntryCreate] = Field(..., min_length=1, max_length=32)


class AiHistoryItemResponse(BaseModel):
    """One persisted AI message for the chat UI."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    model: str | None
    project_id: int | None
    created_at: datetime
