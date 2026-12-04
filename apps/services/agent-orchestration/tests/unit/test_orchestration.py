"""Tests for LangGraph adaptive interview orchestration, coherence, anti-repetition, and agent registry."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from shared_python.security import create_access_token
from src.main import app

client = TestClient(app)


def test_agent_registry_and_langgraph_turn() -> None:
    agents = client.get("/agents")
    assert agents.status_code == 200
    assert agents.json()["count"] >= 10

    token = create_access_token(user_id="00000000-0000-0000-0000-000000000001", email="t@example.com")
    sid = f"sess_{uuid.uuid4().hex[:8]}"

    # Turn 1: Strong answer -> difficulty steps up to advanced and anchors on technical claim
    r1 = client.post(
        "/v1/orchestrate/turn",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "session_id": sid,
            "job_role": "Backend Engineer",
            "difficulty": "intermediate",
            "turn_index": 1,
            "candidate_answer": (
                "In our distributed payment service we used PostgreSQL with MVCC and serializable isolation "
                "plus NATS JetStream outbox events so retries remained idempotent across worker restarts and partitions."
            ),
        },
    )
    assert r1.status_code == 200, r1.text
    assert r1.json()["difficulty"] == "advanced"
    assert r1.json()["next_action"] == "deep_dive"
    q1 = r1.json()["next_question"]

    # Turn 2: Same session -> must not repeat Turn 1 question
    r2 = client.post(
        "/v1/orchestrate/turn",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "session_id": sid,
            "job_role": "Backend Engineer",
            "difficulty": "advanced",
            "turn_index": 2,
            "candidate_answer": (
                "We also added Redis caching with circuit breakers and latency budgets to protect PostgreSQL."
            ),
        },
    )
    assert r2.status_code == 200
    assert r2.json()["next_question"] != q1

    # Turn 3: Uncertain answer in new session -> difficulty steps down
    r3 = client.post(
        "/v1/orchestrate/turn",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "session_id": f"sess_{uuid.uuid4().hex[:8]}",
            "job_role": "Backend Engineer",
            "difficulty": "intermediate",
            "turn_index": 1,
            "candidate_answer": "I am not sure about that.",
        },
    )
    assert r3.status_code == 200
    assert r3.json()["difficulty"] == "beginner"
    assert r3.json()["next_action"] == "step_down"
