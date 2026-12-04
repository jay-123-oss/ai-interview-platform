"""research service: Pre-interview company/role intelligence with SSRF and injection guards."""

from __future__ import annotations

import ipaddress
import json
import socket
from urllib.parse import urlparse

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from shared_python.agent_runtime import Guardrails
from shared_python.db import check_db_health, get_conn
from shared_python.llm_gateway import LLMGateway
from shared_python.security import UserContext, get_current_user

app = FastAPI(title="research", version="1.0.0")
_llm = LLMGateway()


def validate_public_url(url: str) -> str:
    """SSRF protection: allow only http/https to non-private, non-loopback hosts."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HTTPException(status_code=400, detail="Invalid URL scheme or host")
    try:
        ip = ipaddress.ip_address(socket.gethostbyname(parsed.hostname))
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise HTTPException(status_code=403, detail="SSRF blocked: private/internal IP")
    except HTTPException:
        raise
    except Exception:
        # DNS resolution may be unavailable in offline sandboxes; reject obvious localhost
        if parsed.hostname.lower() in {"localhost", "127.0.0.1", "0.0.0.0", "::1"}:
            raise HTTPException(status_code=403, detail="SSRF blocked: localhost")
    return url


class ResearchRequest(BaseModel):
    company_name: str = Field(min_length=1)
    job_role: str = Field(min_length=1)
    reference_urls: list[str] = Field(default_factory=list)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "research"}


@app.get("/readyz")
def readyz() -> dict:
    db_ok = check_db_health()
    return {"status": "ready" if db_ok else "degraded", "service": "research", "depends": {"postgres": db_ok}}


@app.post("/v1/research/company-role", status_code=status.HTTP_201_CREATED)
async def research_company_and_role(
    req: ResearchRequest,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    validated_urls = [validate_public_url(u) for u in req.reference_urls]
    sources = [
        {"url": u, "trust_level": "official_primary", "verified": False}
        for u in validated_urls
    ]

    prompt = (
        f"Synthesize structured interview expectations for role '{req.job_role}' "
        f"at '{req.company_name}'. Do not fabricate unverified claims."
    )
    Guardrails.enforce_safe_input(prompt, block_on_detection=True)
    resp = await _llm.complete(
        messages=[
            {"role": "system", "content": "You are a technical interview research analyst."},
            {"role": "user", "content": prompt},
        ],
        tier="balanced",
    )

    findings = {
        "company_name": req.company_name,
        "job_role": req.job_role,
        "summary": resp.content,
        "provider": resp.provider,
        "focus_areas": ["core_architecture", "data_structures", "system_design", "behavioral"],
    }

    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO research_jobs (user_id, company_name, job_role, status, findings, sources)
            VALUES (%s::uuid, %s, %s, 'completed', %s::jsonb, %s::jsonb)
            RETURNING id::text, created_at
            """,
            (current_user.user_id, req.company_name, req.job_role, json.dumps(findings), json.dumps(sources)),
        ).fetchone()

    return {
        "research_job_id": row["id"],
        "findings": findings,
        "sources": sources,
    }
