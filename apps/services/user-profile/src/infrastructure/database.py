"""user-profile PostgreSQL database operations."""

from __future__ import annotations

import json
import uuid
from typing import Any

from shared_python.db import get_conn


def _serialize_row(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if not row:
        return None
    out = dict(row)
    out["id"] = str(out["id"])
    out["user_id"] = str(out["user_id"])
    return out


def create_profile(
    user_id: str,
    personal_info: dict[str, Any] | None = None,
    education: list[Any] | None = None,
    experience: list[Any] | None = None,
    projects: list[Any] | None = None,
    skills: dict[str, Any] | list[Any] | None = None,
    languages: dict[str, Any] | list[Any] | None = None,
    interview_preferences: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a candidate profile in PostgreSQL."""
    pinfo = personal_info or {}
    candidate_id = pinfo.get("candidate_id") or f"cand_{uuid.uuid4().hex[:12]}"
    skills_json = skills if isinstance(skills, dict) else {"items": skills or []}
    lang_json = languages if isinstance(languages, dict) else {"items": languages or []}
    prefs_json = interview_preferences or {}

    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO candidate_profiles (
                user_id, candidate_id, first_name, last_name, email, phone,
                "current_role", target_role, target_companies, target_job_roles,
                location, timezone, linkedin_url, github_url, portfolio_url,
                education_level, fields_of_study, skills, projects,
                language_proficiency, experience_years, summary_text
            ) VALUES (
                %s::uuid, %s, %s, %s, %s, %s,
                %s, %s, %s::jsonb, %s::jsonb,
                %s, %s, %s, %s, %s,
                %s, %s::jsonb, %s::jsonb, %s::jsonb,
                %s::jsonb, %s, %s
            )
            RETURNING *
            """,
            (
                user_id,
                candidate_id,
                pinfo.get("first_name"),
                pinfo.get("last_name"),
                pinfo.get("email"),
                pinfo.get("phone"),
                pinfo.get("current_role"),
                pinfo.get("target_role"),
                json.dumps(prefs_json.get("target_companies", [])),
                json.dumps(prefs_json.get("target_job_roles", [])),
                pinfo.get("location"),
                pinfo.get("timezone"),
                pinfo.get("linkedin_url"),
                pinfo.get("github_url"),
                pinfo.get("portfolio_url"),
                pinfo.get("education_level"),
                json.dumps(education or []),
                json.dumps(skills_json),
                json.dumps(projects or []),
                json.dumps(lang_json),
                len(experience) if experience else pinfo.get("experience_years"),
                pinfo.get("summary_text"),
            ),
        ).fetchone()
        return _serialize_row(row)  # type: ignore[return-value]


def get_profile(profile_id: str) -> dict[str, Any] | None:
    """Get a candidate profile by UUID."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM candidate_profiles WHERE id = %s::uuid",
            (profile_id,),
        ).fetchone()
        return _serialize_row(row)


def update_profile(profile_id: str, **updates: Any) -> dict[str, Any] | None:
    """Update allowed fields on a candidate profile."""
    allowed_scalar = {
        "first_name",
        "last_name",
        "email",
        "phone",
        "target_role",
        "location",
        "timezone",
        "linkedin_url",
        "github_url",
        "portfolio_url",
        "education_level",
        "experience_years",
        "summary_text",
        "status",
        "is_public",
    }
    allowed_json = {
        "skills",
        "projects",
        "fields_of_study",
        "target_companies",
        "target_job_roles",
        "language_proficiency",
    }
    set_clauses: list[str] = []
    params: list[Any] = []
    for k, v in updates.items():
        if v is None:
            continue
        if k in allowed_scalar:
            set_clauses.append(f"{k} = %s")
            params.append(v)
        elif k in allowed_json:
            set_clauses.append(f"{k} = %s::jsonb")
            params.append(json.dumps(v))
        elif k == "current_role":
            set_clauses.append('"current_role" = %s')
            params.append(v)

    if not set_clauses:
        return get_profile(profile_id)

    params.append(profile_id)
    with get_conn() as conn:
        row = conn.execute(
            f"UPDATE candidate_profiles SET {', '.join(set_clauses)} WHERE id = %s::uuid RETURNING *",
            tuple(params),
        ).fetchone()
        return _serialize_row(row)


def delete_profile(profile_id: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM candidate_profiles WHERE id = %s::uuid",
            (profile_id,),
        )
        return cur.rowcount > 0


def list_profiles(
    user_id: str | None = None, skip: int = 0, limit: int = 100
) -> tuple[list[dict[str, Any]], int]:
    """List profiles with optional user_id filter and pagination."""
    with get_conn() as conn:
        if user_id:
            rows = conn.execute(
                """
                SELECT * FROM candidate_profiles
                WHERE user_id = %s::uuid
                ORDER BY created_at DESC
                OFFSET %s LIMIT %s
                """,
                (user_id, skip, limit),
            ).fetchall()
            total_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM candidate_profiles WHERE user_id = %s::uuid",
                (user_id,),
            ).fetchone()
        else:
            rows = conn.execute(
                """
                SELECT * FROM candidate_profiles
                ORDER BY created_at DESC
                OFFSET %s LIMIT %s
                """,
                (skip, limit),
            ).fetchall()
            total_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM candidate_profiles"
            ).fetchone()
        return [_serialize_row(r) for r in rows], int(total_row["cnt"])  # type: ignore[misc]
