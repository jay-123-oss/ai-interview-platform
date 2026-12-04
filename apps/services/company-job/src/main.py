"""company-job service: Companies, job roles, and industry intelligence CRUD."""

from __future__ import annotations

import json
from typing import Any, Optional

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from shared_python.db import check_db_health, get_conn
from shared_python.security import UserContext, get_current_user

app = FastAPI(title="company-job", version="1.0.0")


class CompanyCreate(BaseModel):
    name: str = Field(min_length=1)
    industry: str = "Software"
    website: Optional[str] = None
    tech_stack: list[str] = Field(default_factory=list)
    engineering_culture: dict[str, Any] = Field(default_factory=dict)


class JobRoleCreate(BaseModel):
    company_id: Optional[str] = None
    title: str = Field(min_length=1)
    level: str = "mid"
    required_skills: list[str] = Field(default_factory=list)
    interview_focus: list[str] = Field(default_factory=list)
    description: str = ""


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "company-job"}


@app.get("/readyz")
def readyz() -> dict:
    db_ok = check_db_health()
    return {"status": "ready" if db_ok else "degraded", "service": "company-job", "depends": {"postgres": db_ok}}


@app.post("/v1/companies", status_code=status.HTTP_201_CREATED)
def create_company(
    req: CompanyCreate,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO companies (name, industry, website, tech_stack, engineering_culture)
            VALUES (%s, %s, %s, %s::jsonb, %s::jsonb)
            ON CONFLICT (name) DO UPDATE
                SET industry = EXCLUDED.industry,
                    website = EXCLUDED.website,
                    tech_stack = EXCLUDED.tech_stack,
                    engineering_culture = EXCLUDED.engineering_culture
            RETURNING id::text, name, industry, website, tech_stack, engineering_culture, created_at
            """,
            (
                req.name,
                req.industry,
                req.website,
                json.dumps(req.tech_stack),
                json.dumps(req.engineering_culture),
            ),
        ).fetchone()
    return {"company": dict(row)}


@app.get("/v1/companies")
def list_companies(limit: int = 50) -> dict:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id::text, name, industry, website, tech_stack, engineering_culture, created_at
            FROM companies
            ORDER BY created_at DESC
            LIMIT %s
            """,
            (limit,),
        ).fetchall()
    return {"companies": [dict(r) for r in rows]}


@app.get("/v1/companies/{company_id}")
def get_company(company_id: str) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT id::text, name, industry, website, tech_stack, engineering_culture, created_at
            FROM companies WHERE id = %s::uuid
            """,
            (company_id,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Company not found")
    return {"company": dict(row)}


@app.post("/v1/roles", status_code=status.HTTP_201_CREATED)
def create_job_role(
    req: JobRoleCreate,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO job_roles (company_id, title, level, required_skills, interview_focus, description)
            VALUES (%s::uuid, %s, %s, %s::jsonb, %s::jsonb, %s)
            RETURNING id::text, company_id::text, title, level, required_skills, interview_focus, description, created_at
            """,
            (
                req.company_id,
                req.title,
                req.level,
                json.dumps(req.required_skills),
                json.dumps(req.interview_focus),
                req.description,
            ),
        ).fetchone()
    return {"role": dict(row)}


@app.get("/v1/roles")
def list_job_roles(company_id: Optional[str] = None, limit: int = 50) -> dict:
    with get_conn() as conn:
        if company_id:
            rows = conn.execute(
                """
                SELECT id::text, company_id::text, title, level, required_skills, interview_focus, description, created_at
                FROM job_roles WHERE company_id = %s::uuid
                ORDER BY created_at DESC LIMIT %s
                """,
                (company_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id::text, company_id::text, title, level, required_skills, interview_focus, description, created_at
                FROM job_roles ORDER BY created_at DESC LIMIT %s
                """,
                (limit,),
            ).fetchall()
    return {"roles": [dict(r) for r in rows]}
