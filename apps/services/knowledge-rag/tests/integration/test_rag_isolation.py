"""Integration tests for knowledge-rag: Qdrant hybrid search, citations, and isolation."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from shared_python.db import get_conn
from shared_python.security import create_access_token
from src.main import app

client = TestClient(app)


def _create_user() -> tuple[str, str]:
    email = f"rag_{uuid.uuid4().hex[:12]}@example.com"
    with get_conn() as conn:
        uid = conn.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, 'h') RETURNING id::text",
            (email,),
        ).fetchone()["id"]
    return uid, create_access_token(user_id=uid, email=email, role="candidate")


def _cleanup_user(uid: str) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM users WHERE id = %s::uuid", (uid,))


def test_rag_ingest_query_and_candidate_isolation() -> None:
    uid_a, token_a = _create_user()
    uid_b, token_b = _create_user()
    secret_marker = f"secret_project_{uuid.uuid4().hex[:8]}"

    try:
        # User A ingests a candidate_private document
        ing = client.post(
            "/v1/rag/ingest",
            headers={"Authorization": f"Bearer {token_a}"},
            json={
                "source_type": "candidate_resume",
                "source_title": "User A Private Resume",
                "content": f"# Experience\nBuilt {secret_marker} using FastAPI and PostgreSQL.\n\n```python\ndef solve():\n    return 42\n```",
                "access_policy": "candidate_private",
                "trust_level": "official_primary",
            },
        )
        assert ing.status_code == 201, ing.text
        assert ing.json()["chunks_indexed"] >= 1

        # User A can retrieve their private document with citations
        qa = client.post(
            "/v1/rag/query",
            headers={"Authorization": f"Bearer {token_a}"},
            json={"query": secret_marker, "top_k": 5},
        )
        assert qa.status_code == 200, qa.text
        cites_a = qa.json()["citations"]
        assert any(c["source_title"] == "User A Private Resume" for c in cites_a)

        # User B MUST NOT retrieve User A's private document
        qb = client.post(
            "/v1/rag/query",
            headers={"Authorization": f"Bearer {token_b}"},
            json={"query": secret_marker, "top_k": 5},
        )
        assert qb.status_code == 200, qb.text
        cites_b = qb.json()["citations"]
        assert not any(c["source_title"] == "User A Private Resume" for c in cites_b)
    finally:
        _cleanup_user(uid_a)
        _cleanup_user(uid_b)
