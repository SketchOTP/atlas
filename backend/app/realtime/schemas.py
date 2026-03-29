"""Compact JSON messages pushed to dashboard WebSocket clients."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class WsSystemPing(BaseModel):
    """Server heartbeat so proxies and browsers keep the socket warm."""

    kind: Literal["system.ping"] = "system.ping"
    ts: float


class WsSystemStatus(BaseModel):
    """Optional snapshot of core flags (small payload)."""

    kind: Literal["system.status"] = "system.status"
    lm_studio_reachable: bool
    chat_model: str | None = None


class WsPluginEvent(BaseModel):
    """Plugin lifecycle or telemetry (emitted by core/plugins later)."""

    kind: Literal["plugin.event"] = "plugin.event"
    plugin_id: str
    event: str
    data: dict[str, Any] = Field(default_factory=dict)


class WsAiDelta(BaseModel):
    """Streaming assistant token or completion marker."""

    kind: Literal["ai.delta"] = "ai.delta"
    text: str = ""
    done: bool = False


class WsClientPong(BaseModel):
    """Client ack for `system.ping` (ignored beyond connection liveness)."""

    kind: Literal["client.pong"] = "client.pong"
    ts: float | None = None
