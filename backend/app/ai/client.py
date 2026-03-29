"""HTTP client for LM Studio OpenAI-compatible `/v1/chat/completions`."""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator
from typing import Any

import httpx

logger = logging.getLogger(__name__)

# Merged with `lm_studio` from atlas.config.json (file wins on key collision).
_DEFAULT_LM_STUDIO: dict[str, Any] = {
    "base_url": "http://127.0.0.1:1234/v1",
    "api_key": "lm-studio",
    "chat_model": "qwen3.5-4b",
    "request_timeout_seconds": 120.0,
}


class AIClient:
    """Async adapter for local chat completions (buffered or SSE stream)."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        chat_model: str,
        request_timeout_seconds: float,
    ) -> None:
        self._base = base_url.rstrip("/")
        self._api_key = api_key
        self._chat_model = chat_model
        self._timeout = httpx.Timeout(request_timeout_seconds)

    @classmethod
    def from_merged_lm_config(cls, lm_section: dict[str, Any] | None) -> AIClient:
        """Build a client from `file_config['lm_studio']` merged with defaults."""
        merged = {**_DEFAULT_LM_STUDIO, **(lm_section or {})}
        return cls(
            base_url=str(merged["base_url"]),
            api_key=str(merged.get("api_key", _DEFAULT_LM_STUDIO["api_key"])),
            chat_model=str(merged.get("chat_model", _DEFAULT_LM_STUDIO["chat_model"])),
            request_timeout_seconds=float(
                merged.get("request_timeout_seconds", _DEFAULT_LM_STUDIO["request_timeout_seconds"])
            ),
        )

    def _headers(self) -> dict[str, str]:
        """Return Authorization + JSON headers for LM Studio."""
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    @property
    def chat_model(self) -> str:
        """Default chat model id sent to LM Studio when requests omit `model`."""
        return self._chat_model

    def _resolve_model(self, override: str | None) -> str:
        """Use request override when provided, else configured chat model."""
        return (override or self._chat_model).strip()

    async def chat_complete(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float | None = None,
    ) -> tuple[str, str]:
        """POST non-streaming chat completion; return (content, model_used)."""
        use_model = self._resolve_model(model)
        url = f"{self._base}/chat/completions"
        payload: dict[str, Any] = {
            "model": use_model,
            "messages": messages,
            "stream": False,
        }
        if temperature is not None:
            payload["temperature"] = temperature
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(url, json=payload, headers=self._headers())
            response.raise_for_status()
            data = response.json()
        choices = data.get("choices") or []
        if not choices:
            raise ValueError("LM Studio returned no choices")
        message = choices[0].get("message") or {}
        content = message.get("content")
        if content is None:
            raise ValueError("LM Studio returned no message content")
        return str(content), use_model

    async def chat_complete_stream(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
    ) -> AsyncIterator[str]:
        """Stream assistant text chunks from OpenAI-style SSE lines."""
        use_model = self._resolve_model(model)
        url = f"{self._base}/chat/completions"
        payload = {
            "model": use_model,
            "messages": messages,
            "stream": True,
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            async with client.stream(
                "POST",
                url,
                json=payload,
                headers=self._headers(),
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.strip():
                        continue
                    if line.startswith("data:"):
                        raw = line[5:].strip()
                    else:
                        raw = line.strip()
                    if raw == "[DONE]":
                        break
                    try:
                        obj = json.loads(raw)
                    except json.JSONDecodeError:
                        logger.debug("Skip non-JSON stream line: %s", raw[:200])
                        continue
                    for choice in obj.get("choices") or []:
                        delta = choice.get("delta") or {}
                        piece = delta.get("content")
                        if piece:
                            yield str(piece)
