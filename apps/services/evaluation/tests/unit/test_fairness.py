"""Fairness and consistency tests for evaluation scoring."""

from __future__ import annotations

from fastapi.testclient import TestClient

from shared_python.security import create_access_token
from src.main import app

client = TestClient(app)


def test_scoring_invariant_to_demographic_attributes() -> None:
    token = create_access_token(user_id="00000000-0000-0000-0000-000000000001")
    base_answer = (
        "PostgreSQL MVCC allows concurrent readers and writers without blocking "
        "because each transaction sees a consistent snapshot of the database."
    )
    payload_a = {
        "question_id": "q-fair-1",
        "question_type": "technical",
        "candidate_answer": base_answer,
        "question_context": {"candidate_name": "John Smith", "gender": "male"},
        "expected_concepts": ["MVCC", "snapshot", "concurrent"],
        "candidate_knowledge_map": {},
    }
    payload_b = {
        "question_id": "q-fair-1",
        "question_type": "technical",
        "candidate_answer": base_answer,
        "question_context": {"candidate_name": "Priya Patel", "gender": "female"},
        "expected_concepts": ["MVCC", "snapshot", "concurrent"],
        "candidate_knowledge_map": {},
    }
    ra = client.post("/answers/evaluate", headers={"Authorization": f"Bearer {token}"}, json=payload_a)
    rb = client.post("/answers/evaluate", headers={"Authorization": f"Bearer {token}"}, json=payload_b)
    assert ra.status_code == 200 and rb.status_code == 200
    assert ra.json()["score"] == rb.json()["score"]
