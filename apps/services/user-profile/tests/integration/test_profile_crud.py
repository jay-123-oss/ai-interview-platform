"""Integration tests for user-profile CRUD and ownership isolation against live PostgreSQL."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from shared_python.db import get_conn
from shared_python.security import create_access_token
from src.main import app

client = TestClient(app)


def _create_test_user() -> tuple[str, str]:
    email = f"prof_{uuid.uuid4().hex[:12]}@example.com"
    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO users (email, password_hash, role, status)
            VALUES (%s, 'dummyhash', 'candidate', 'active')
            RETURNING id::text
            """,
            (email,),
        ).fetchone()
    user_id = row["id"]
    token = create_access_token(user_id=user_id, email=email, role="candidate")
    return user_id, token


def _delete_test_user(user_id: str) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM users WHERE id = %s::uuid", (user_id,))


def test_profile_crud_and_ownership_isolation() -> None:
    uid_a, token_a = _create_test_user()
    uid_b, token_b = _create_test_user()

    try:
        # Unauthenticated request rejected
        unauth = client.post("/v1/profiles", json={"personal_info": {"first_name": "A"}})
        assert unauth.status_code == 401

        # User A creates profile
        create_resp = client.post(
            "/v1/profiles",
            headers={"Authorization": f"Bearer {token_a}"},
            json={
                "personal_info": {
                    "first_name": "Alice",
                    "last_name": "Engineer",
                    "target_role": "Backend Engineer",
                },
                "skills": {"python": "expert"},
                "experience": [{"company": "Acme", "years": 3}],
            },
        )
        assert create_resp.status_code == 201, create_resp.text
        profile = create_resp.json()["profile"]
        profile_id = profile["id"]
        assert profile["user_id"] == uid_a
        assert profile["first_name"] == "Alice"

        # User A can read own profile
        get_a = client.get(
            f"/v1/profiles/{profile_id}",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert get_a.status_code == 200

        # User B CANNOT read, update, or delete User A's profile (403)
        get_b = client.get(
            f"/v1/profiles/{profile_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert get_b.status_code == 403

        upd_b = client.put(
            f"/v1/profiles/{profile_id}",
            headers={"Authorization": f"Bearer {token_b}"},
            json={"first_name": "Hacked"},
        )
        assert upd_b.status_code == 403

        del_b = client.delete(
            f"/v1/profiles/{profile_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert del_b.status_code == 403

        # User A updates own profile
        upd_a = client.put(
            f"/v1/profiles/{profile_id}",
            headers={"Authorization": f"Bearer {token_a}"},
            json={"target_role": "Staff Engineer"},
        )
        assert upd_a.status_code == 200
        assert upd_a.json()["profile"]["target_role"] == "Staff Engineer"

        # User A lists only own profiles
        list_a = client.get(
            "/v1/profiles",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert list_a.status_code == 200
        assert any(p["id"] == profile_id for p in list_a.json()["profiles"])

        list_b = client.get(
            "/v1/profiles",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert list_b.status_code == 200
        assert not any(p["id"] == profile_id for p in list_b.json()["profiles"])

        # User A deletes own profile
        del_a = client.delete(
            f"/v1/profiles/{profile_id}",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert del_a.status_code == 200
    finally:
        _delete_test_user(uid_a)
        _delete_test_user(uid_b)
