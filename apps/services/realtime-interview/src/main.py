"""realtime-interview service: Authenticated WebSocket streaming, voice adapters, and latency."""

from __future__ import annotations

import json
import os
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from shared_python.db import check_db_health, get_conn
from shared_python.llm_gateway import LLMGateway
from shared_python.security import decode_token

app = FastAPI(title="realtime-interview", version="1.0.0")
_llm = LLMGateway()


class VoiceProviderStatus:
    """Reports real ASR/TTS availability; never fakes live audio providers."""

    @staticmethod
    def status() -> dict[str, str]:
        asr_key = bool(os.getenv("ASR_API_KEY", ""))
        tts_key = bool(os.getenv("TTS_API_KEY", ""))
        return {
            "asr": "REAL_PROVIDER" if asr_key else "BLOCKED_EXTERNAL_CREDENTIAL",
            "tts": "REAL_PROVIDER" if tts_key else "BLOCKED_EXTERNAL_CREDENTIAL",
            "text_fallback": "AVAILABLE",
        }


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "realtime-interview"}


@app.get("/readyz")
def readyz() -> dict:
    return {
        "status": "ready",
        "service": "realtime-interview",
        "depends": ["redis", "nats", "postgres"],
        "voice_providers": VoiceProviderStatus.status(),
    }


def _authenticate_ws(websocket: WebSocket, session_id: str) -> str | None:
    """Validate Bearer JWT from query param ?token= or Authorization header + session ownership."""
    token = websocket.query_params.get("token")
    if not token:
        auth = websocket.headers.get("authorization", "")
        if auth.startswith("Bearer "):
            token = auth.split(" ", 1)[1]
    if not token:
        return None
    try:
        payload = decode_token(token, expected_type="access")
    except ValueError:
        return None

    # If session_id is a UUID in interview_sessions, enforce ownership
    try:
        uuid.UUID(session_id)
        with get_conn() as conn:
            row = conn.execute(
                "SELECT user_id::text FROM interview_sessions WHERE id = %s::uuid",
                (session_id,),
            ).fetchone()
            if row and payload.role != "admin" and row["user_id"] != payload.sub:
                return "FORBIDDEN"
    except ValueError:
        pass
    return payload.sub


@app.websocket("/ws/interview/{session_id}")
async def interview_stream(websocket: WebSocket, session_id: str) -> None:
    """Authenticated bi-directional streaming socket with partial transcripts and interrupts."""
    user_id = _authenticate_ws(websocket, session_id)
    if user_id is None:
        await websocket.close(code=4401, reason="Authentication required")
        return
    if user_id == "FORBIDDEN":
        await websocket.close(code=4403, reason="Access denied")
        return

    await websocket.accept()
    interrupted = False
    await websocket.send_json(
        {
            "type": "session_ready",
            "session_id": session_id,
            "user_id": user_id,
            "ai_identity": "AI Interviewer",
            "voice_providers": VoiceProviderStatus.status(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )
    try:
        while True:
            raw = await websocket.receive_text()
            msg: dict[str, Any] = json.loads(raw)
            msg_type = msg.get("type", "transcript_final")

            if msg_type == "ping":
                await websocket.send_json({"type": "pong", "ts": datetime.now(timezone.utc).isoformat()})
                continue

            if msg_type == "interrupt":
                interrupted = True
                await websocket.send_json(
                    {
                        "type": "interrupted_ack",
                        "session_id": session_id,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                )
                continue

            if msg_type == "transcript_partial":
                await websocket.send_json({"type": "listening", "partial": msg.get("text", "")})
                continue

            if msg_type == "transcript_final":
                interrupted = False
                t0 = time.monotonic()
                text = msg.get("text", "")
                resp = await _llm.complete(
                    messages=[
                        {"role": "system", "content": "Respond concisely and naturally as an AI technical interviewer."},
                        {"role": "user", "content": text},
                    ],
                    tier="fast",
                )
                latency_ms = round((time.monotonic() - t0) * 1000, 2)
                if not interrupted:
                    await websocket.send_json(
                        {
                            "type": "interviewer_response",
                            "session_id": session_id,
                            "text": resp.content,
                            "latency_ms": latency_ms,
                            "provider": resp.provider,
                            "provider_mode": "REAL_PROVIDER" if resp.provider != "local_fallback" else "DETERMINISTIC_FALLBACK",
                        }
                    )
    except WebSocketDisconnect:
        return
