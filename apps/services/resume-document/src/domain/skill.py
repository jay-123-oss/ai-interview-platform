"""Skill entity extracted from a resume."""
from __future__ import annotations


class Skill:
    """A skill extracted from a resume."""
    def __init__(
        self,
        name: str,
        level: Optional[str] = None,
        category: Optional[str] = None,
        years_experience: Optional[float] = None,
        proficiency: Optional[float] = None,
    ):
        self.name = name
        self.level = level  # e.g., "beginner", "intermediate", "advanced", "expert"
        self.category = category  # e.g., "programming", "frameworks", "tools", "soft_skills"
        self.years_experience = years_experience
        self.proficiency = proficiency  # 0.0 to 1.0

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "level": self.level,
            "category": self.category,
            "years_experience": self.years_experience,
            "proficiency": self.proficiency,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Skill:
        return cls(
            name=data.get("name", ""),
            level=data.get("level"),
            category=data.get("category"),
            years_experience=data.get("years_experience"),
            proficiency=data.get("proficiency"),
        )