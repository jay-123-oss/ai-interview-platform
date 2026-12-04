"""Integration tests for interview-mgmt session persistence, turns, pause/resume, and ownership."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from shared_python.db import get_conn
from shared_python.security import create_access_token
from src.main import app

client = TestClient(app)


def _create_user() -> tuple[str, str]:
    email = f"int_{uuid.uuid4().hex[:10]}@example.com"
    with get_conn() as conn:
        uid = conn.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, 'h') RETURNING id::text",
            (email,),
        ).fetchone()["id"]
    return uid, create_access_token(user_id=uid, email=email, role="candidate")


def test_interview_session_lifecycle_and_isolation() -> None:
    uid_a, token_a = _create_user()
    uid_b, token_b = _create_user()
    try:
        start = client.post(
            "/v1/interviews",
            headers={"Authorization": f"Bearer {token_a}"},
            json={"job_role": "Senior Python Engineer", "interview_type": "technical", "personality": "deep_technical"},
        )
        assert start.status_code == 201, start.text
        sid = start.json()["session"]["id"]

        # Another user cannot access or submit to session
        forb = client.get(f"/v1/interviews/{sid}", headers={"Authorization": f"Bearer {token_b}"})
        assert forb.status_code == 403

        # Submit detailed answer -> difficulty escalates
        ans = client.post(
            f"/v1/interviews/{sid}/answer",
            headers={"Authorization": f"Bearer {token_a}"},
            json={
                "answer": (
                    "We partitioned our PostgreSQL tables by tenant_id and used connection pooling "
                    "with pgbouncer. To avoid cascading timeouts, we enforced circuit breakers and "
                    "idempotency keys on every mutation endpoint across our microservices."
                )
            },
        )
        assert ans.status_code == 200, ans.text
        assert ans.json()["difficulty"] == "advanced"

        # Pause & resume
        assert client.post(f"/v1/interviews/{sid}/pause", headers={"Authorization": f"Bearer {token_a}"}).json()["status"] == "paused"
        assert client.post(f"/v1/interviews/{sid}/resume", headers={"Authorization": f"Bearer {token_a}"}).json()["status"] == "in_progress"
        assert client.post(f"/v1/interviews/{sid}/end", headers={"Authorization": f"Bearer {token_a}"}).json()["status"] == "completed"

        hist = client.get(f"/v1/interviews/{sid}", headers={"Authorization": f"Bearer {token_a}"})
        assert hist.status_code == 200
        assert len(hist.json()["turns"]) == 3
    finally:
        with get_conn() as conn:
            conn.execute("DELETE FROM users WHERE id IN (%s::uuid, %s::uuid)", (uid_a, uid_b))
