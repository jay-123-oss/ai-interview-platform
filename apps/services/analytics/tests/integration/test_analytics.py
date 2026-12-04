"""Integration tests for analytics service."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from shared_python.db import get_conn
from shared_python.security import create_access_token
from src.main import app

client = TestClient(app)


def test_analytics_overview_and_timeseries() -> None:
    email = f"ana_{uuid.uuid4().hex[:10]}@example.com"
    with get_conn() as conn:
        uid = conn.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, 'h') RETURNING id::text",
            (email,),
        ).fetchone()["id"]
    token = create_access_token(user_id=uid, email=email)
    try:
        snap = client.post(
            "/v1/analytics/snapshot",
            headers={"Authorization": f"Bearer {token}"},
            json={"interviews_completed": 2, "avg_score": 84.5, "skill_scores": {"python": 90}},
        )
        assert snap.status_code == 201, snap.text

        ov = client.get("/v1/analytics/overview", headers={"Authorization": f"Bearer {token}"})
        assert ov.status_code == 200
        assert ov.json()["user_id"] == uid

        ts = client.get("/v1/analytics/timeseries", headers={"Authorization": f"Bearer {token}"})
        assert ts.status_code == 200
        assert len(ts.json()["series"]) == 1
        assert ts.json()["series"][0]["avg_score"] == 84.5
    finally:
        with get_conn() as conn:
            conn.execute("DELETE FROM users WHERE id = %s::uuid", (uid,))
