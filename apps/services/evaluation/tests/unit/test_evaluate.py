"""Unit and DB persistence tests for evaluation service."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from shared_python.db import get_conn
from shared_python.security import create_access_token
from src.main import app

client = TestClient(app)


def test_evaluate_answer_valid() -> None:
    email = f"ev_{uuid.uuid4().hex[:10]}@example.com"
    with get_conn() as conn:
        uid = conn.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, 'h') RETURNING id::text",
            (email,),
        ).fetchone()["id"]
    token = create_access_token(user_id=uid, email=email)
    try:
        response = client.post(
            "/answers/evaluate",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "question_id": "q123",
                "question_type": "technical",
                "candidate_answer": "The function returns the sum of two numbers because addition is associative.",
                "question_context": {"topic": "python", "difficulty": "medium"},
                "expected_concepts": ["sum", "addition", "function"],
                "candidate_knowledge_map": {"python": 0.8},
            },
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["rubric_version"] == "rubric_v1.0"
        assert "demonstrated_knowledge" in data
        assert "missing_concepts" in data
    finally:
        with get_conn() as conn:
            conn.execute("DELETE FROM users WHERE id = %s::uuid", (uid,))


def test_evaluate_answer_missing_fields() -> None:
    token = create_access_token(user_id="00000000-0000-0000-0000-000000000001")
    response = client.post(
        "/answers/evaluate",
        headers={"Authorization": f"Bearer {token}"},
        json={"question_id": "q123"},
    )
    assert response.status_code == 422
