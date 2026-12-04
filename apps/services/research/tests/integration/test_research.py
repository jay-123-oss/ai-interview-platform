"""Integration tests for research service including SSRF blocking."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from shared_python.db import get_conn
from shared_python.security import create_access_token
from src.main import app

client = TestClient(app)


def test_research_ssrf_and_persistence() -> None:
    email = f"rs_{uuid.uuid4().hex[:10]}@example.com"
    with get_conn() as conn:
        uid = conn.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, 'h') RETURNING id::text",
            (email,),
        ).fetchone()["id"]
    token = create_access_token(user_id=uid, email=email, role="candidate")
    try:
        # SSRF attempt must be blocked
        ssrf = client.post(
            "/v1/research/company-role",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "company_name": "TestCo",
                "job_role": "Backend Engineer",
                "reference_urls": ["http://127.0.0.1:8080/admin"],
            },
        )
        assert ssrf.status_code == 403

        # Valid public URL succeeds
        ok = client.post(
            "/v1/research/company-role",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "company_name": "Acme Corp",
                "job_role": "Senior Python Engineer",
                "reference_urls": ["https://example.com/engineering"],
            },
        )
        assert ok.status_code == 201, ok.text
        assert ok.json()["findings"]["company_name"] == "Acme Corp"
    finally:
        with get_conn() as conn:
            conn.execute("DELETE FROM users WHERE id = %s::uuid", (uid,))
