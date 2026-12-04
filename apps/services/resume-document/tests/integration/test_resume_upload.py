"""Integration tests for resume-document upload, parsing, DB persistence, and ownership."""

from __future__ import annotations

import io
import uuid

from fastapi.testclient import TestClient

from shared_python.db import get_conn
from shared_python.security import create_access_token
from src.main import app

client = TestClient(app)


def _create_user() -> tuple[str, str]:
    email = f"res_{uuid.uuid4().hex[:12]}@example.com"
    with get_conn() as conn:
        row = conn.execute(
            "INSERT INTO users (email, password_hash, role, status) VALUES (%s, 'h', 'candidate', 'active') RETURNING id::text",
            (email,),
        ).fetchone()
    uid = row["id"]
    return uid, create_access_token(user_id=uid, email=email, role="candidate")


def _cleanup_user(uid: str) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM users WHERE id = %s::uuid", (uid,))


def test_resume_upload_parse_and_ownership() -> None:
    uid_a, token_a = _create_user()
    uid_b, token_b = _create_user()
    try:
        resume_txt = b"Jane Doe\nSkills: Python, FastAPI, PostgreSQL, Docker, Kubernetes\nEducation\nMIT\nB.S. Computer Science\n2021\n"
        resp = client.post(
            "/api/v1/resume/upload",
            headers={"Authorization": f"Bearer {token_a}"},
            files={"file": ("jane_resume.txt", io.BytesIO(resume_txt), "text/plain")},
        )
        assert resp.status_code == 201, resp.text
        data = resp.json()
        doc_id = data["document"]["id"]
        assert data["document"]["processing_status"] == "completed"
        skill_names = {s["name"].lower() for s in data["parsed"]["skills"]}
        assert "python" in skill_names
        assert "docker" in skill_names

        # Owner can read
        get_a = client.get(
            f"/api/v1/resume/{doc_id}",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert get_a.status_code == 200

        # Another user cannot read (403)
        get_b = client.get(
            f"/api/v1/resume/{doc_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert get_b.status_code == 403
    finally:
        _cleanup_user(uid_a)
        _cleanup_user(uid_b)
