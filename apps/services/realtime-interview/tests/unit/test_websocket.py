"""WebSocket auth, streaming, and interruption tests for realtime-interview."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from shared_python.security import create_access_token
from src.main import app

client = TestClient(app)


def test_websocket_rejects_unauthenticated() -> None:
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/interview/sess-ws-unauth"):
            pass


def test_websocket_streaming_and_interrupt() -> None:
    token = create_access_token(user_id="00000000-0000-0000-0000-000000000001")
    with client.websocket_connect(f"/ws/interview/sess-ws-1?token={token}") as ws:
        ready = ws.receive_json()
        assert ready["type"] == "session_ready"
        assert ready["ai_identity"] == "AI Interviewer"
        assert "voice_providers" in ready

        ws.send_json({"type": "transcript_partial", "text": "I built a"})
        listening = ws.receive_json()
        assert listening["type"] == "listening"

        ws.send_json({"type": "interrupt"})
        ack = ws.receive_json()
        assert ack["type"] == "interrupted_ack"

        ws.send_json({"type": "transcript_final", "text": "I built a distributed cache with Redis."})
        resp = ws.receive_json()
        assert resp["type"] == "interviewer_response"
        assert "latency_ms" in resp
        assert resp["provider_mode"] in ("REAL_PROVIDER", "DETERMINISTIC_FALLBACK")
