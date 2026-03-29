"""Request/response shapes for the local AI HTTP API."""

from typing import Literal

from pydantic import BaseModel, Field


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
