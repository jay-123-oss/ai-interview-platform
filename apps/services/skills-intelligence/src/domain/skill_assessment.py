"""Skill assessment models for the Skills Intelligence Agent."""
from __future__ import annotations

from datetime import datetime
from .skill_level import SkillLevel, ProficiencyLevel, SkillCategory


class SkillLevelAssessment:
    """Assessment of a skill at a particular level (claimed, demonstrated, verified)."""
    def __init__(
        self,
        skill_name: str,
        level: SkillLevel,
        proficiency: Optional[float] = None,
        category: Optional[SkillCategory] = None,
        evidence: Optional[list] = None,
        assessed_at: Optional[str] = None,
        assessor: Optional[str] = None,
    ):
        self.skill_name = skill_name
        self.level = level
        self.proficiency = proficiency
        self.category = category
        self.evidence = evidence or []
        self.assessed_at = assessed_at or datetime.utcnow().isoformat()
        self.assessor = assessor

    def to_dict(self) -> dict:
        return {
            "skill_name": self.skill_name,
            "level": self.level.value,
            "proficiency": self.proficiency,
            "category": self.category.value if self.category else None,
            "evidence": self.evidence,
            "assessed_at": self.assessed_at,
            "assessor": self.assessor,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SkillLevelAssessment":
        return cls(
            skill_name=data.get("skill_name", ""),
            level=SkillLevel(data.get("level", "claimed")),
            proficiency=data.get("proficiency"),
            category=SkillCategory(data.get("category")) if data.get("category") else None,
            evidence=data.get("evidence", []),
            assessed_at=data.get("assessed_at"),
            assessor=data.get("assessor"),
        )


class ClaimedSkill(SkillLevelAssessment):
    """A skill claimed by the candidate (from resume/application)."""
    def __init__(
        self,
        skill_name: str,
        proficiency: Optional[float] = None,
        category: Optional[SkillCategory] = None,
        evidence: Optional[list] = None,
    ):
        super().__init__(
            skill_name=skill_name,
            level=SkillLevel.CLAIMED,
            proficiency=proficiency,
            category=category,
            evidence=evidence,
            assessed_at=None,
        )


class DemonstratedSkill(SkillLevelAssessment):
    """A skill demonstrated by the candidate (in interview or test)."""
    def __init__(
        self,
        skill_name: str,
        proficiency: Optional[float] = None,
        category: Optional[SkillCategory] = None,
        evidence: Optional[list] = None,
        assessment_method: Optional[str] = None,
    ):
        super().__init__(
            skill_name=skill_name,
            level=SkillLevel.DEMONSTRATED,
            proficiency=proficiency,
            category=category,
            evidence=evidence,
            assessed_at=None,
            assessor=assessment_method,
        )


class VerifiedSkill(SkillLevelAssessment):
    """A skill verified through references, work products, or validated assessment."""
    def __init__(
        self,
        skill_name: str,
        proficiency: Optional[float] = None,
        category: Optional[SkillCategory] = None,
        evidence: Optional[list] = None,
        verification_source: Optional[str] = None,
        verified_at: Optional[str] = None,
    ):
        super().__init__(
            skill_name=skill_name,
            level=SkillLevel.VERIFIED,
            proficiency=proficiency,
            category=category,
            evidence=evidence,
            assessed_at=verified_at,
            assessor=verification_source,
        )