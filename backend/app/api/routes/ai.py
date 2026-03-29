"""Chat HTTP API backed by LM Studio (local)."""

import json

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

from app.ai.schemas import AiChatRequest, AiChatResponse
from app.api.deps import check_ai_chat_rate_limit

router = APIRouter()


def _ai_client(request: Request):
    """Return the lifespan-bound AIClient or 503 if missing."""
    client = getattr(request.app.state, "ai_client", None)
    if client is None:
        raise HTTPException(status_code=503, detail="AI client not initialized")
    return client


@router.post("/chat")
async def chat(body: AiChatRequest, request: Request):
    """Run chat completion; set `stream: true` for `text/event-stream` SSE."""
    check_ai_chat_rate_limit(request)
    ai = _ai_client(request)
    payload_messages = [m.model_dump() for m in body.messages]

    if body.stream:

        async def event_stream():
            """Forward token deltas as SSE `data: {"content":"..."}` lines."""
            try:
                async for chunk in ai.chat_complete_stream(
                    payload_messages,
                    model=body.model,
                ):
                    line = json.dumps({"content": chunk}, ensure_ascii=False)
                    yield f"data: {line}\n\n".encode("utf-8")
                yield b"data: [DONE]\n\n"
            except httpx.HTTPStatusError as exc:
                err = json.dumps(
                    {
                        "error": exc.response.text[:2000],
                        "status_code": exc.response.status_code,
                    }
                )
                yield f"data: {err}\n\n".encode("utf-8")

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    try:
        content, model_used = await ai.chat_complete(
            payload_messages,
            model=body.model,
        )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=exc.response.text[:4000],
        ) from exc
    except (ValueError, httpx.HTTPError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return JSONResponse(AiChatResponse(content=content, model=model_used).model_dump())
