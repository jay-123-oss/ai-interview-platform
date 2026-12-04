"""Skills result container for the Skills Intelligence Agent."""
from __future__ import annotations

from datetime import datetime
from .skill_assessment import SkillLevelAssessment, ClaimedSkill, DemonstratedSkill, VerifiedSkill


class SkillsResult:
    """Container for all skill assessments for a candidate."""
    def __init__(
        self,
        candidate_id: str,
        claimed_skills: Optional[list] = None,
        demonstrated_skills: Optional[list] = None,
        verified_skills: Optional[list] = None,
        updated_at: Optional[str] = None,
    ):
        self.candidate_id = candidate_id
        self.claimed_skills = claimed_skills or []
        self.demonstrated_skills = demonstrated_skills or []
        self.verified_skills = verified_skills or []
        self.updated_at = updated_at or datetime.utcnow().isoformat()

    def to_dict(self) -> dict:
        return {
            "candidate_id": self.candidate_id,
            "claimed_skills": [s.to_dict() for s in self.claimed_skills],
            "demonstrated_skills": [s.to_dict() for s in self.demonstrated_skills],
            "verified_skills": [s.to_dict() for s in self.verified_skills],
            "coverage_gaps": self.coverage_gaps,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SkillsResult":
        return cls(
            candidate_id=data.get("candidate_id", ""),
            claimed_skills=[SkillLevelAssessment.from_dict(s) for s in data.get("claimed_skills", [])],
            demonstrated_skills=[SkillLevelAssessment.from_dict(s) for s in data.get("demonstrated_skills", [])],
            verified_skills=[SkillLevelAssessment.from_dict(s) for s in data.get("verified_skills", [])],
            updated_at=data.get("updated_at"),
        )

    @property
    def all_skills(self) -> list:
        """Return all skills across all levels."""
        return self.claimed_skills + self.demonstrated_skills + self.verified_skills

    @property
    def primary_skills(self) -> list:
        """Return top skills by proficiency across all levels."""
        all_skills = self.all_skills
        return sorted(
            [s for s in all_skills if s.proficiency is not None],
            key=lambda s: s.proficiency,
            reverse=True,
        )[:10]

    @property
    def coverage_gaps(self) -> dict:
        """Identify gaps between claimed and verified skills."""
        claimed_names = {s.skill_name for s in self.claimed_skills}
        verified_names = {s.skill_name for s in self.verified_skills}
        gaps = claimed_names - verified_names
        return {
            "claimed_but_not_verified": list(gaps),
            "verification_rate": len(verified_names) / max(len(claimed_names), 1),
        }