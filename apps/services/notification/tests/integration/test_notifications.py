"""Integration tests for notification service."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from shared_python.db import get_conn
from shared_python.security import create_access_token
from src.main import app

client = TestClient(app)


def test_notifications_lifecycle_and_ownership() -> None:
    email_a = f"n1_{uuid.uuid4().hex[:10]}@example.com"
    email_b = f"n2_{uuid.uuid4().hex[:10]}@example.com"
    with get_conn() as conn:
        ua = conn.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, 'h') RETURNING id::text",
            (email_a,),
        ).fetchone()["id"]
        ub = conn.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, 'h') RETURNING id::text",
            (email_b,),
        ).fetchone()["id"]
    ta = create_access_token(user_id=ua, email=email_a)
    tb = create_access_token(user_id=ub, email=email_b)
    try:
        created = client.post(
            "/v1/notifications",
            headers={"Authorization": f"Bearer {ta}"},
            json={"channel": "in_app", "title": "Interview Ready", "body": "Your blueprint is ready."},
        )
        assert created.status_code == 201, created.text
        nid = created.json()["notification"]["id"]

        listed = client.get("/v1/notifications", headers={"Authorization": f"Bearer {ta}"})
        assert listed.status_code == 200
        assert listed.json()["unread_count"] == 1

        # User B cannot mark User A's notification read
        forb = client.post(f"/v1/notifications/{nid}/read", headers={"Authorization": f"Bearer {tb}"})
        assert forb.status_code == 403

        # User A marks read
        read = client.post(f"/v1/notifications/{nid}/read", headers={"Authorization": f"Bearer {ta}"})
        assert read.status_code == 200
        listed_after = client.get("/v1/notifications", headers={"Authorization": f"Bearer {ta}"})
        assert listed_after.json()["unread_count"] == 0
    finally:
        with get_conn() as conn:
            conn.execute("DELETE FROM users WHERE id IN (%s::uuid, %s::uuid)", (ua, ub))
