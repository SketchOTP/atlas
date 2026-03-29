"""Shared FastAPI dependencies (rate limits, etc.)."""

import time

from fastapi import HTTPException, Request

# Minimum seconds between chat requests from the same client IP (local dev).
_AI_CHAT_COOLDOWN_SEC = 2.0


def check_ai_chat_rate_limit(request: Request) -> None:
    """Reject chat POSTs that arrive faster than the cooldown from the same client IP."""
    if not hasattr(request.app.state, "ai_chat_last"):
        request.app.state.ai_chat_last = {}
    ip = (request.client.host if request.client else "") or "unknown"
    now = time.time()
    last_map: dict[str, float] = request.app.state.ai_chat_last
    prev = last_map.get(ip, 0.0)
    if now - prev < _AI_CHAT_COOLDOWN_SEC:
        raise HTTPException(
            status_code=429,
            detail="Too many chat requests; wait a moment before sending again.",
        )
    last_map[ip] = now
