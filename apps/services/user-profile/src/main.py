"""user-profile service entrypoint with JWT auth and ownership isolation."""

from __future__ import annotations

import os
import sys
from typing import Any, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from shared_python.db import check_db_health
from shared_python.security import UserContext, get_current_user, require_owner
from api.routes import router as api_router  # noqa: E402
from infrastructure.database import (  # noqa: E402
    create_profile,
    delete_profile,
    get_profile,
    list_profiles,
    update_profile,
)

app = FastAPI(
    title="user-profile",
    version="1.0.0",
    description="Candidate profile CRUD service for AI Interview Platform",
)

app.include_router(api_router)


class ProfileCreateRequest(BaseModel):
    personal_info: dict[str, Any] = Field(default_factory=dict)
    education: list[Any] = Field(default_factory=list)
    experience: list[Any] = Field(default_factory=list)
    projects: list[Any] = Field(default_factory=list)
    skills: dict[str, Any] | list[Any] = Field(default_factory=dict)
    languages: dict[str, Any] | list[Any] = Field(default_factory=dict)
    interview_preferences: dict[str, Any] = Field(default_factory=dict)


class ProfileUpdateRequest(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    current_role: Optional[str] = None
    target_role: Optional[str] = None
    location: Optional[str] = None
    timezone: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    education_level: Optional[str] = None
    experience_years: Optional[int] = None
    summary_text: Optional[str] = None
    skills: Optional[dict[str, Any]] = None
    projects: Optional[list[Any]] = None
    fields_of_study: Optional[list[Any]] = None
    target_companies: Optional[list[Any]] = None
    target_job_roles: Optional[list[Any]] = None


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "user-profile"}


@app.get("/readyz")
def readyz() -> dict:
    db_ok = check_db_health()
    return {
        "status": "ready" if db_ok else "degraded",
        "service": "user-profile",
        "depends": {"postgres": db_ok},
    }


@app.post("/v1/profiles", status_code=status.HTTP_201_CREATED)
def create_profile_endpoint(
    payload: ProfileCreateRequest,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    profile = create_profile(
        user_id=current_user.user_id,
        personal_info=payload.personal_info,
        education=payload.education,
        experience=payload.experience,
        projects=payload.projects,
        skills=payload.skills,
        languages=payload.languages,
        interview_preferences=payload.interview_preferences,
    )
    return {"status": "created", "profile": profile}


@app.get("/v1/profiles/{profile_id}")
def get_profile_endpoint(
    profile_id: str,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    profile = get_profile(profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    require_owner(profile["user_id"], current_user)
    return {"status": "retrieved", "profile": profile}


@app.put("/v1/profiles/{profile_id}")
def update_profile_endpoint(
    profile_id: str,
    payload: ProfileUpdateRequest,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    existing = get_profile(profile_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    require_owner(existing["user_id"], current_user)
    updated = update_profile(profile_id, **payload.model_dump(exclude_unset=True))
    return {"status": "updated", "profile": updated}


@app.delete("/v1/profiles/{profile_id}")
def delete_profile_endpoint(
    profile_id: str,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    existing = get_profile(profile_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    require_owner(existing["user_id"], current_user)
    delete_profile(profile_id)
    return {"status": "deleted", "profile_id": profile_id}


@app.get("/v1/profiles")
def list_profiles_endpoint(
    skip: int = 0,
    limit: int = 100,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    target_user_id = None if current_user.role == "admin" else current_user.user_id
    profiles, total = list_profiles(user_id=target_user_id, skip=skip, limit=limit)
    return {
        "status": "listed",
        "profiles": profiles,
        "total": total,
        "skip": skip,
        "limit": limit,
    }
