"""resume-document service entrypoint with authenticated multipart upload and DB persistence."""

from __future__ import annotations

import hashlib
import json
import os
import uuid
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile, status

from shared_python.db import check_db_health, get_conn
from shared_python.security import UserContext, get_current_user

app = FastAPI(title="resume-document", version="1.0.0")

ALLOWED_EXTENSIONS = {"pdf", "docx", "doc", "txt", "md"}
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
UPLOAD_ROOT = Path(os.getenv("RESUME_UPLOAD_DIR", "/tmp/interview_resumes"))


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "resume-document"}


@app.get("/readyz")
def readyz() -> dict:
    db_ok = check_db_health()
    return {
        "status": "ready" if db_ok else "degraded",
        "service": "resume-document",
        "depends": {"postgres": db_ok},
    }


def _parse_file_by_ext(file_path: str, ext: str) -> dict:
    if ext == "pdf":
        from .infrastructure.pdf_parser import PDFResumeParser

        return PDFResumeParser().parse(file_path).to_dict()
    if ext in ("docx", "doc"):
        from .infrastructure.docx_parser import DOCXResumeParser

        return DOCXResumeParser().parse(file_path).to_dict()
    if ext in ("txt", "md"):
        from .infrastructure.docx_parser import TextResumeParser

        return TextResumeParser().parse(file_path).to_dict()
    raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")


@app.post("/api/v1/resume/upload", status_code=status.HTTP_201_CREATED)
async def upload_and_parse_resume(
    file: UploadFile = File(...),
    candidate_profile_id: Optional[str] = Form(None),
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    """Upload a resume (PDF/DOCX/TXT/MD), compute SHA-256, parse entities, and persist."""
    filename = Path(file.filename or "resume.txt").name
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 10 MB limit")

    sha256_hash = hashlib.sha256(content).hexdigest()
    user_dir = UPLOAD_ROOT / current_user.user_id
    user_dir.mkdir(parents=True, exist_ok=True)
    doc_uuid = str(uuid.uuid4())
    safe_path = user_dir / f"{doc_uuid}.{ext}"
    safe_path.write_bytes(content)

    parsed_data = _parse_file_by_ext(str(safe_path), ext)

    # Resolve candidate_profile_id for DB foreign key if not provided
    with get_conn() as conn:
        if candidate_profile_id:
            prof = conn.execute(
                "SELECT id::text, user_id::text FROM candidate_profiles WHERE id = %s::uuid",
                (candidate_profile_id,),
            ).fetchone()
            if not prof:
                raise HTTPException(status_code=404, detail="Candidate profile not found")
            if current_user.role != "admin" and prof["user_id"] != current_user.user_id:
                raise HTTPException(status_code=403, detail="Access denied")
            profile_id = prof["id"]
        else:
            prof = conn.execute(
                "SELECT id::text FROM candidate_profiles WHERE user_id = %s::uuid ORDER BY created_at DESC LIMIT 1",
                (current_user.user_id,),
            ).fetchone()
            if not prof:
                prof = conn.execute(
                    """
                    INSERT INTO candidate_profiles (user_id, candidate_id)
                    VALUES (%s::uuid, %s)
                    RETURNING id::text
                    """,
                    (current_user.user_id, f"cand_{uuid.uuid4().hex[:12]}"),
                ).fetchone()
            profile_id = prof["id"]

        row = conn.execute(
            """
            INSERT INTO resume_documents (
                id, candidate_id, user_id, original_filename, storage_path,
                file_type, file_size, mime_type, sha256_hash,
                processing_status, parsed_data, parsed_at
            ) VALUES (
                %s::uuid, %s::uuid, %s::uuid, %s, %s,
                %s, %s, %s, %s,
                'completed', %s::jsonb, NOW()
            )
            RETURNING id::text, candidate_id::text, user_id::text, original_filename,
                      file_type, file_size, sha256_hash, processing_status, created_at
            """,
            (
                doc_uuid,
                profile_id,
                current_user.user_id,
                filename,
                str(safe_path),
                ext,
                len(content),
                file.content_type,
                sha256_hash,
                json.dumps(parsed_data),
            ),
        ).fetchone()

    return {
        "document": dict(row),
        "parsed": parsed_data,
    }


@app.get("/api/v1/resume/{document_id}")
def get_resume_document(
    document_id: str,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT id::text, candidate_id::text, user_id::text, original_filename,
                   file_type, file_size, sha256_hash, processing_status, parsed_data, created_at
            FROM resume_documents
            WHERE id = %s::uuid
            """,
            (document_id,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Resume document not found")
    if current_user.role != "admin" and row["user_id"] != current_user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    return dict(row)


@app.get("/api/v1/resume")
def list_resume_documents(
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id::text, candidate_id::text, original_filename,
                   file_type, file_size, sha256_hash, processing_status, created_at
            FROM resume_documents
            WHERE user_id = %s::uuid
            ORDER BY created_at DESC
            """,
            (current_user.user_id,),
        ).fetchall()
    return {"documents": [dict(r) for r in rows]}


@app.put("/api/v1/resume/{document_id}/review")
def review_and_correct_resume(
    document_id: str,
    parsed_data: dict,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    """Allow candidate to review and correct extracted resume information."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT user_id::text FROM resume_documents WHERE id = %s::uuid",
            (document_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Resume document not found")
        if current_user.role != "admin" and row["user_id"] != current_user.user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        updated = conn.execute(
            """
            UPDATE resume_documents
            SET parsed_data = %s::jsonb, updated_at = NOW()
            WHERE id = %s::uuid
            RETURNING id::text, original_filename, parsed_data, updated_at
            """,
            (json.dumps(parsed_data), document_id),
        ).fetchone()
    return {"status": "reviewed", "document": dict(updated)}
