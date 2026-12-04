"""Integration tests for file-media upload, download, ownership, and delete."""

from __future__ import annotations

import io
import uuid

from fastapi.testclient import TestClient

from shared_python.db import get_conn
from shared_python.security import create_access_token
from src.main import app

client = TestClient(app)


def _create_user() -> tuple[str, str]:
    email = f"med_{uuid.uuid4().hex[:10]}@example.com"
    with get_conn() as conn:
        uid = conn.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, 'h') RETURNING id::text",
            (email,),
        ).fetchone()["id"]
    return uid, create_access_token(user_id=uid, email=email)


def test_media_upload_isolation_and_delete() -> None:
    uid_a, token_a = _create_user()
    uid_b, token_b = _create_user()
    try:
        up = client.post(
            "/v1/media/upload",
            headers={"Authorization": f"Bearer {token_a}"},
            data={"bucket": "documents", "is_public": "false"},
            files={"file": ("notes.txt", io.BytesIO(b"hello media"), "text/plain")},
        )
        assert up.status_code == 201, up.text
        fid = up.json()["file"]["id"]

        # Owner can download
        dl_a = client.get(
            f"/v1/media/{fid}/download",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert dl_a.status_code == 200
        assert dl_a.content == b"hello media"

        # Other user gets 403
        dl_b = client.get(
            f"/v1/media/{fid}/download",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert dl_b.status_code == 403

        # Owner deletes
        dele = client.delete(
            f"/v1/media/{fid}",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert dele.status_code == 200
    finally:
        with get_conn() as conn:
            conn.execute("DELETE FROM users WHERE id IN (%s::uuid, %s::uuid)", (uid_a, uid_b))
