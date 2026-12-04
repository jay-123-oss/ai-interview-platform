"""Skills Intelligence Agent API routes."""

from __future__ import annotations

import json
import uuid
from typing import Any, Optional

from fastapi import APIRouter, Body, Depends, HTTPException

from shared_python.db import get_conn
from shared_python.security import UserContext, get_current_user
from src.domain import (
    ClaimedSkill,
    DemonstratedSkill,
    SkillCategory,
    SkillLevelAssessment,
    VerifiedSkill,
)
from src.domain.skills_result import SkillsResult

router = APIRouter(prefix="/v1", tags=["skills-intelligence"])


def _persist_skills_if_uuid(candidate_id: str, result_dict: dict[str, Any]) -> None:
    """Persist assessment to skills_assessments if candidate_id is a valid profile UUID."""
    try:
        uuid.UUID(candidate_id)
    except ValueError:
        return
    try:
        with get_conn() as conn:
            row = conn.execute(
                "SELECT id FROM candidate_profiles WHERE id = %s::uuid",
                (candidate_id,),
            ).fetchone()
            if not row:
                return
            conn.execute(
                """
                INSERT INTO skills_assessments (
                    candidate_id, claimed_skills, demonstrated_skills, verified_skills,
                    overall_confidence
                ) VALUES (%s::uuid, %s::jsonb, %s::jsonb, %s::jsonb, %s)
                """,
                (
                    candidate_id,
                    json.dumps(result_dict["claimed_skills"]),
                    json.dumps(result_dict["demonstrated_skills"]),
                    json.dumps(result_dict["verified_skills"]),
                    round(result_dict["coverage_gaps"]["verification_rate"] * 100, 2),
                ),
            )
    except Exception:
        # Keep API resilient if DB row doesn't exist yet in isolated unit runs
        pass


@router.post("/assess-skills", summary="Assess skills at claimed/demonstrated/verified levels")
def assess_skills(
    candidate_id: str = Body(..., embed=True),
    claimed_skills: Optional[list] = Body(None, embed=True),
    demonstrated_skills: Optional[list] = Body(None, embed=True),
    verified_skills: Optional[list] = Body(None, embed=True),
) -> dict:
    result = SkillsResult(candidate_id=candidate_id)
    if claimed_skills:
        result.claimed_skills = [SkillLevelAssessment.from_dict(s) for s in claimed_skills]
    if demonstrated_skills:
        result.demonstrated_skills = [SkillLevelAssessment.from_dict(s) for s in demonstrated_skills]
    if verified_skills:
        result.verified_skills = [SkillLevelAssessment.from_dict(s) for s in verified_skills]
    out = result.to_dict()
    _persist_skills_if_uuid(candidate_id, out)
    return out


@router.get("/{candidate_id}/profile", summary="Get skills profile for candidate")
def get_skills_profile(
    candidate_id: str,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    try:
        uuid.UUID(candidate_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid candidate_id UUID") from exc

    with get_conn() as conn:
        prof = conn.execute(
            "SELECT user_id::text FROM candidate_profiles WHERE id = %s::uuid",
            (candidate_id,),
        ).fetchone()
        if not prof:
            raise HTTPException(status_code=404, detail="Candidate profile not found")
        if current_user.role != "admin" and prof["user_id"] != current_user.user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        row = conn.execute(
            """
            SELECT claimed_skills, demonstrated_skills, verified_skills, updated_at
            FROM skills_assessments
            WHERE candidate_id = %s::uuid
            ORDER BY assessment_date DESC
            LIMIT 1
            """,
            (candidate_id,),
        ).fetchone()
    if not row:
        return SkillsResult(candidate_id=candidate_id).to_dict()
    return SkillsResult(
        candidate_id=candidate_id,
        claimed_skills=[SkillLevelAssessment.from_dict(s) for s in (row["claimed_skills"] or [])],
        demonstrated_skills=[SkillLevelAssessment.from_dict(s) for s in (row["demonstrated_skills"] or [])],
        verified_skills=[SkillLevelAssessment.from_dict(s) for s in (row["verified_skills"] or [])],
        updated_at=row["updated_at"].isoformat() if row["updated_at"] else None,
    ).to_dict()


def _consolidate_impl(
    candidate_id: str,
    resume_skills: Optional[list],
    interview_evidence: Optional[list],
    reference_validations: Optional[list],
) -> dict:
    result = SkillsResult(candidate_id=candidate_id)
    if resume_skills:
        for skill_data in resume_skills:
            result.claimed_skills.append(
                ClaimedSkill(
                    skill_name=skill_data.get("name", ""),
                    proficiency=skill_data.get("proficiency"),
                    category=SkillCategory(skill_data.get("category") or "unspecified"),
                    evidence=skill_data.get("evidence"),
                )
            )
    if interview_evidence:
        for evidence_data in interview_evidence:
            result.demonstrated_skills.append(
                DemonstratedSkill(
                    skill_name=evidence_data.get("skill_name", ""),
                    proficiency=evidence_data.get("proficiency"),
                    category=SkillCategory(evidence_data.get("category") or "unspecified"),
                    evidence=evidence_data.get("evidence"),
                    assessment_method=evidence_data.get("method"),
                )
            )
    if reference_validations:
        for validation_data in reference_validations:
            result.verified_skills.append(
                VerifiedSkill(
                    skill_name=validation_data.get("skill_name", ""),
                    proficiency=validation_data.get("proficiency"),
                    category=SkillCategory(validation_data.get("category") or "unspecified"),
                    evidence=validation_data.get("evidence"),
                    verification_source=validation_data.get("source"),
                    verified_at=validation_data.get("verified_at"),
                )
            )
    out = result.to_dict()
    _persist_skills_if_uuid(candidate_id, out)
    return out


@router.post("/consolidate", summary="Consolidate skills from profile data")
def consolidate_skills_body(
    candidate_id: str = Body(..., embed=True),
    resume_skills: Optional[list] = Body(None, embed=True),
    interview_evidence: Optional[list] = Body(None, embed=True),
    reference_validations: Optional[list] = Body(None, embed=True),
) -> dict:
    return _consolidate_impl(
        candidate_id, resume_skills, interview_evidence, reference_validations
    )


@router.post("/{candidate_id}/consolidate", summary="Consolidate skills for candidate")
def consolidate_skills(
    candidate_id: str,
    resume_skills: Optional[list] = Body(None),
    interview_evidence: Optional[list] = Body(None),
    reference_validations: Optional[list] = Body(None),
) -> dict:
    return _consolidate_impl(
        candidate_id, resume_skills, interview_evidence, reference_validations
    )
