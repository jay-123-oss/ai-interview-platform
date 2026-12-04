"""Integration tests for company-job CRUD."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from shared_python.db import get_conn
from shared_python.security import create_access_token
from src.main import app

client = TestClient(app)


def test_company_and_role_crud() -> None:
    token = create_access_token(user_id="00000000-0000-0000-0000-000000000001")
    cname = f"TestCorp_{uuid.uuid4().hex[:8]}"
    comp = client.post(
        "/v1/companies",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": cname,
            "industry": "AI Infrastructure",
            "tech_stack": ["Python", "FastAPI", "PostgreSQL", "Qdrant"],
        },
    )
    assert comp.status_code == 201, comp.text
    cid = comp.json()["company"]["id"]

    try:
        role = client.post(
            "/v1/roles",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "company_id": cid,
                "title": "Staff Backend Engineer",
                "level": "staff",
                "required_skills": ["Python", "Distributed Systems"],
            },
        )
        assert role.status_code == 201, role.text
        roles = client.get(f"/v1/roles?company_id={cid}").json()["roles"]
        assert len(roles) == 1
        assert roles[0]["title"] == "Staff Backend Engineer"
    finally:
        with get_conn() as conn:
            conn.execute("DELETE FROM companies WHERE id = %s::uuid", (cid,))
