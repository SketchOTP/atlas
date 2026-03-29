"""In-process WebSocket fan-out with periodic server pings."""

from __future__ import annotations

import asyncio
import logging
import time
from fastapi import WebSocket
from pydantic import BaseModel

from app.realtime.schemas import WsAiDelta, WsPluginEvent, WsSystemPing, WsSystemStatus

logger = logging.getLogger(__name__)


class WebSocketManager:
    """Track dashboard sockets, broadcast typed events, and run heartbeat loop."""

    def __init__(self, heartbeat_interval_seconds: float = 30.0) -> None:
        self._heartbeat_interval = heartbeat_interval_seconds
        self._clients: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    @property
    def client_count(self) -> int:
        """Number of currently registered connections."""
        return len(self._clients)

    async def connect(self, websocket: WebSocket) -> None:
        """Accept handshake and register client."""
        await websocket.accept()
        async with self._lock:
            self._clients.add(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        """Remove client from fan-out set."""
        async with self._lock:
            self._clients.discard(websocket)

    def _serialize(self, message: BaseModel) -> str:
        """Serialize to compact JSON (UTF-8 text frame)."""
        return message.model_dump_json(exclude_none=True)

    async def broadcast_model(self, message: BaseModel) -> None:
        """Send one Pydantic message to every live socket; drop broken peers."""
        text = self._serialize(message)
        async with self._lock:
            targets = list(self._clients)
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_text(text)
            except Exception:
                logger.debug("WebSocket send failed; dropping client", exc_info=True)
                dead.append(ws)
        for ws in dead:
            await self.disconnect(ws)

    async def emit_system_ping(self) -> None:
        """Broadcast a timestamped ping."""
        await self.broadcast_model(WsSystemPing(ts=time.time()))

    async def emit_system_status(self, *, lm_ok: bool, chat_model: str | None) -> None:
        """Broadcast a small status snapshot."""
        await self.broadcast_model(
            WsSystemStatus(lm_studio_reachable=lm_ok, chat_model=chat_model)
        )

    async def emit_plugin_event(self, plugin_id: str, event: str, data: dict) -> None:
        """Broadcast a plugin-scoped event."""
        await self.broadcast_model(
            WsPluginEvent(plugin_id=plugin_id, event=event, data=data)
        )

    async def emit_ai_delta(self, text: str = "", *, done: bool = False) -> None:
        """Broadcast a streaming AI token or completion flag."""
        await self.broadcast_model(WsAiDelta(text=text, done=done))

    async def run_heartbeat_forever(self) -> None:
        """Background task: emit `system.ping` on an interval until cancelled."""
        try:
            while True:
                await asyncio.sleep(self._heartbeat_interval)
                await self.emit_system_ping()
        except asyncio.CancelledError:
            return

    async def close_all(self) -> None:
        """Close every connection (shutdown)."""
        async with self._lock:
            clients = list(self._clients)
            self._clients.clear()
        for ws in clients:
            try:
                await ws.close()
            except Exception:
                logger.debug("WebSocket close failed", exc_info=True)
