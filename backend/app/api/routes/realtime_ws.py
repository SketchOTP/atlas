"""Browser WebSocket for dashboard push (plugins, AI, system)."""

import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.realtime.schemas import WsClientPong, WsSystemStatus

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/stream")
async def dashboard_stream(websocket: WebSocket) -> None:
    """Bidirectional stream: server pushes typed events; client may send `client.pong`."""
    app = websocket.app
    manager = getattr(app.state, "ws_manager", None)
    if manager is None:
        await websocket.close(code=1011)
        return

    await manager.connect(websocket)
    lm_ok = bool(getattr(app.state, "lm_studio_reachable", False))
    ai = getattr(app.state, "ai_client", None)
    chat_model = ai.chat_model if ai else None
    await websocket.send_text(
        WsSystemStatus(lm_studio_reachable=lm_ok, chat_model=chat_model).model_dump_json(
            exclude_none=True
        )
    )
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if payload.get("kind") == "client.pong":
                try:
                    WsClientPong.model_validate(payload)
                except Exception:
                    pass
    except WebSocketDisconnect:
        logger.debug("WebSocket client disconnected")
    finally:
        await manager.disconnect(websocket)
