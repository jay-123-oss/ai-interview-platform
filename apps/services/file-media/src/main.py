"""file-media service: Object storage metadata, uploads, access control, and downloads."""

from __future__ import annotations

import hashlib
import os
import uuid
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from shared_python.db import check_db_health, get_conn
from shared_python.security import UserContext, get_current_user, require_owner

app = FastAPI(title="file-media", version="1.0.0")

MEDIA_ROOT = Path(os.getenv("MEDIA_STORAGE_DIR", "/tmp/interview_media"))
ALLOWED_BUCKETS = {"resumes", "recordings", "avatars", "documents"}
MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25 MB


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "file-media"}


@app.get("/readyz")
def readyz() -> dict:
    db_ok = check_db_health()
    return {"status": "ready" if db_ok else "degraded", "service": "file-media", "depends": {"postgres": db_ok}}


@app.post("/v1/media/upload", status_code=status.HTTP_201_CREATED)
async def upload_media(
    file: UploadFile = File(...),
    bucket: Literal["resumes", "recordings", "avatars", "documents"] = Form("documents"),
    is_public: bool = Form(False),
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    if bucket not in ALLOWED_BUCKETS:
        raise HTTPException(status_code=400, detail="Invalid bucket")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 25 MB limit")

    filename = Path(file.filename or "file.bin").name
    file_id = str(uuid.uuid4())
    sha256_hash = hashlib.sha256(content).hexdigest()
    object_key = f"{bucket}/{current_user.user_id}/{file_id}_{filename}"
    dest = MEDIA_ROOT / object_key
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(content)

    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO media_files (
                id, user_id, bucket, object_key, original_filename,
                content_type, size_bytes, sha256_hash, is_public
            ) VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id::text, user_id::text, bucket, object_key, original_filename,
                      content_type, size_bytes, sha256_hash, is_public, created_at
            """,
            (
                file_id,
                current_user.user_id,
                bucket,
                object_key,
                filename,
                file.content_type or "application/octet-stream",
                len(content),
                sha256_hash,
                is_public,
            ),
        ).fetchone()
    return {"file": dict(row), "download_url": f"/v1/media/{file_id}/download"}


@app.get("/v1/media/{file_id}")
def get_media_metadata(
    file_id: str,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT id::text, user_id::text, bucket, object_key, original_filename,
                   content_type, size_bytes, sha256_hash, is_public, created_at
            FROM media_files WHERE id = %s::uuid
            """,
            (file_id,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="File not found")
    if not row["is_public"]:
        require_owner(row["user_id"], current_user)
    return {"file": dict(row)}


@app.get("/v1/media/{file_id}/download")
def download_media(
    file_id: str,
    current_user: UserContext = Depends(get_current_user),
) -> FileResponse:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT user_id::text, object_key, original_filename, content_type, is_public FROM media_files WHERE id = %s::uuid",
            (file_id,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="File not found")
    if not row["is_public"]:
        require_owner(row["user_id"], current_user)
    path = MEDIA_ROOT / row["object_key"]
    if not path.exists():
        raise HTTPException(status_code=404, detail="Stored object missing")
    return FileResponse(
        path=str(path),
        filename=row["original_filename"],
        media_type=row["content_type"] or "application/octet-stream",
    )


@app.delete("/v1/media/{file_id}")
def delete_media(
    file_id: str,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT user_id::text, object_key FROM media_files WHERE id = %s::uuid",
            (file_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="File not found")
        require_owner(row["user_id"], current_user)
        conn.execute("DELETE FROM media_files WHERE id = %s::uuid", (file_id,))
    path = MEDIA_ROOT / row["object_key"]
    if path.exists():
        path.unlink()
    return {"status": "deleted", "file_id": file_id}
