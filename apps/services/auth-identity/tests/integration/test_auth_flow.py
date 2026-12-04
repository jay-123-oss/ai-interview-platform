"""Integration tests for auth-identity against live PostgreSQL."""

from __future__ import annotations

import base64
import json
import uuid

from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)


def test_full_auth_lifecycle_and_jwt_security() -> None:
    email = f"test_{uuid.uuid4().hex[:12]}@example.com"
    password = "StrongPassword123!"

    # 1. Register
    reg = client.post(
        "/auth/register",
        json={"email": email, "password": password, "full_name": "Test Candidate"},
    )
    assert reg.status_code == 201, reg.text
    tokens = reg.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens
    user_id = tokens["user_id"]

    # 2. Duplicate registration rejected
    dup = client.post("/auth/register", json={"email": email, "password": password})
    assert dup.status_code == 409

    # 3. Forged / tampered JWT must be rejected
    header, payload, sig = tokens["access_token"].split(".")
    decoded_payload = json.loads(base64.urlsafe_b64decode(payload + "=="))
    decoded_payload["role"] = "admin"
    tampered_payload = (
        base64.urlsafe_b64encode(json.dumps(decoded_payload).encode())
        .rstrip(b"=")
        .decode()
    )
    forged_token = f"{header}.{tampered_payload}.{sig}"
    forged_resp = client.get(
        "/auth/me", headers={"Authorization": f"Bearer {forged_token}"}
    )
    assert forged_resp.status_code == 401

    # 4. Valid /auth/me
    me = client.get(
        "/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"}
    )
    assert me.status_code == 200, me.text
    assert me.json()["email"] == email
    assert me.json()["user_id"] == user_id
    assert me.json()["role"] == "candidate"

    # 5. Wrong password rejected
    bad_login = client.post(
        "/auth/login", json={"email": email, "password": "WrongPassword!"}
    )
    assert bad_login.status_code == 401

    # 6. Login succeeds
    login = client.post("/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    login_tokens = login.json()

    # 7. Refresh token rotation
    refreshed = client.post(
        "/auth/refresh", json={"refresh_token": login_tokens["refresh_token"]}
    )
    assert refreshed.status_code == 200
    new_tokens = refreshed.json()
    assert new_tokens["refresh_token"] != login_tokens["refresh_token"]

    # Old refresh token must now be rejected (revoked)
    reuse = client.post(
        "/auth/refresh", json={"refresh_token": login_tokens["refresh_token"]}
    )
    assert reuse.status_code == 401

    # 8. Account deletion cleans up user
    deleted = client.delete(
        "/auth/account",
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert deleted.status_code == 200
    assert deleted.json()["status"] == "deleted"

    # Deleted user's token no longer resolves
    after_del = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert after_del.status_code == 404
