"""LM Studio / OpenAI-compatible chat adapter."""

from app.ai.client import AIClient
from app.ai.schemas import AiChatRequest, AiChatResponse, ChatMessage

__all__ = ["AIClient", "AiChatRequest", "AiChatResponse", "ChatMessage"]
