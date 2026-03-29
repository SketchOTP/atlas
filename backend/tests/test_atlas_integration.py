"""Integration tests for Atlas Definition of Done (local-only, no LM Studio required)."""

from __future__ import annotations

import asyncio
import json

import pytest

from app.ai.client import AIClient
from app.realtime.schemas import WsPluginEvent


def test_health_ok(client):
    """API process responds on /api/health."""
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json().get("status") == "ok" or "ok" in r.json().values()


def test_core_shell_exposes_status(client):
    """Core shell bootstrapped: status JSON includes LM + model fields."""
    r = client.get("/api/core/status")
    assert r.status_code == 200
    body = r.json()
    assert "lm_studio_reachable" in body
    assert "chat_model" in body


def test_plugins_list_includes_example_echo(client):
    """At least one plugin (bundled example_echo) is discoverable."""
    r = client.get("/api/plugins/")
    assert r.status_code == 200
    plugins = r.json().get("plugins", [])
    ids = {p.get("plugin_id") for p in plugins}
    assert "example_echo" in ids


def test_plugin_run_example_echo_sandboxed(client):
    """Subprocess plugin run returns structured success without crashing the API."""
    r = client.post(
        "/api/plugins/example_echo/run",
        json={"input": {"hello": "atlas"}},
    )
    assert r.status_code == 200
    body = r.json()
    assert body.get("ok") is True
    assert body.get("output", {}).get("echo") == {"hello": "atlas"}


def test_websocket_system_status_then_plugin_event(client):
    """WebSocket delivers system.status on connect; manager can push plugin.event."""
    with client.websocket_connect("/api/ws/stream") as ws:
        first = json.loads(ws.receive_text())
        assert first["kind"] == "system.status"
        assert "lm_studio_reachable" in first

        async def push_plugin_tick() -> None:
            await client.app.state.ws_manager.broadcast_model(
                WsPluginEvent(
                    plugin_id="example_echo",
                    event="integration.tick",
                    data={"value": 42.0},
                )
            )

        asyncio.run(push_plugin_tick())

        second = json.loads(ws.receive_text())
        assert second["kind"] == "plugin.event"
        assert second["plugin_id"] == "example_echo"
        assert second["data"].get("value") == 42.0


async def _fake_chat_complete(self, messages, model=None, temperature=None):
    """Stub LM Studio non-stream response."""
    return ("Integration OK", "integration-mock")


async def _fake_chat_stream(self, messages, model=None):
    """Stub LM Studio streaming deltas."""
    yield "Int"
    yield "egration"


def test_ai_chat_non_stream_mocked_no_external_llm(client, monkeypatch):
    """POST /api/ai/chat works with AIClient patched (no real LM Studio)."""
    monkeypatch.setattr(AIClient, "chat_complete", _fake_chat_complete)
    r = client.post(
        "/api/ai/chat",
        json={
            "messages": [{"role": "user", "content": "ping"}],
            "stream": False,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body.get("content") == "Integration OK"
    assert body.get("model") == "integration-mock"


def test_ai_chat_stream_mocked(client, monkeypatch):
    """Streaming chat returns SSE chunks when AIClient stream is patched."""
    monkeypatch.setattr(AIClient, "chat_complete_stream", _fake_chat_stream)
    with client.stream(
        "POST",
        "/api/ai/chat",
        json={
            "messages": [{"role": "user", "content": "hi"}],
            "stream": True,
        },
    ) as r:
        assert r.status_code == 200
        raw = "".join(chunk.decode("utf-8", errors="replace") for chunk in r.iter_bytes())
    assert "Integration" in raw or "content" in raw
    assert "[DONE]" in raw or "data:" in raw


def test_ai_history_roundtrip(client, monkeypatch):
    """Persist and reload chat rows via DataStore-backed HTTP API."""
    monkeypatch.setattr(AIClient, "chat_complete", _fake_chat_complete)
    empty = client.get("/api/ai/history?limit=50")
    assert empty.status_code == 200
    n0 = len(empty.json())

    save = client.post(
        "/api/ai/history",
        json={
            "messages": [
                {"role": "user", "content": "store me"},
                {"role": "assistant", "content": "stored"},
            ]
        },
    )
    assert save.status_code == 200
    assert save.json().get("ok") is True

    loaded = client.get("/api/ai/history?limit=50")
    assert loaded.status_code == 200
    rows = loaded.json()
    assert len(rows) >= n0 + 2
    assert rows[-2]["role"] == "user"
    assert rows[-2]["content"] == "store me"
    assert rows[-1]["role"] == "assistant"
    assert rows[-1]["content"] == "stored"


def test_architect_project_crud_and_chat_mocked(client, monkeypatch):
    """Architect CRUD + chat uses system+history user message and mocked LM (no real LM Studio)."""
    monkeypatch.setattr(AIClient, "chat_complete", _fake_chat_complete)

    create = client.post("/api/architect/projects", json={"name": "Roadmap"})
    assert create.status_code == 200
    pid = create.json()["id"]

    listed = client.get("/api/architect/projects")
    assert listed.status_code == 200
    assert any(p["id"] == pid for p in listed.json())

    chat = client.post(
        f"/api/architect/projects/{pid}/chat",
        json={"content": "What is the next step?"},
    )
    assert chat.status_code == 200
    assert chat.json().get("content") == "Integration OK"

    msgs = client.get(f"/api/architect/projects/{pid}/messages")
    assert msgs.status_code == 200
    rows = msgs.json()
    assert len(rows) >= 2
    assert rows[-2]["role"] == "user"
    assert rows[-1]["role"] == "assistant"

    deleted = client.delete(f"/api/architect/projects/{pid}")
    assert deleted.status_code == 200


def test_definition_of_done_surface_area():
    """Map DoD bullets to tests in this file (documentation anchor)."""
    covered = {
        "core shell /api/core/status": "test_core_shell_exposes_status",
        "plugin loads + run": "test_plugins_list_includes_example_echo + test_plugin_run_example_echo_sandboxed",
        "live chart data path (WS plugin.event)": "test_websocket_system_status_then_plugin_event",
        "AI chat (mocked LM)": "test_ai_chat_non_stream_mocked_no_external_llm",
        "history persistence": "test_ai_history_roundtrip",
    }
    assert len(covered) >= 4
