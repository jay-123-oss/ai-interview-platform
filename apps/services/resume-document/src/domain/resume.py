"""Resume domain model representing a complete parsed resume."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from .education import Education
from .experience import Experience
from .project import Project
from .skill import Skill


class Resume:
    """A complete resume with all extracted entities."""
    def __init__(
        self,
        file_name: str,
        file_path: str,
        parsed_at: datetime,
        text_content: str,
        skills: Optional[List[Skill]] = None,
        educations: Optional[List[Education]] = None,
        experiences: Optional[List[Experience]] = None,
        projects: Optional[List[Project]] = None,
        contact_info: Optional[dict] = None,
    ):
        self.file_name = file_name
        self.file_path = file_path
        self.parsed_at = parsed_at
        self.text_content = text_content
        self.skills = skills or []
        self.educations = educations or []
        self.experiences = experiences or []
        self.projects = projects or []
        self.contact_info = contact_info or {}

    def to_dict(self) -> dict:
        return {
            "file_name": self.file_name,
            "file_path": self.file_path,
            "parsed_at": self.parsed_at.isoformat() if isinstance(self.parsed_at, datetime) else self.parsed_at,
            "text_content": self.text_content,
            "skills": [s.to_dict() for s in self.skills],
            "educations": [e.to_dict() for e in self.educations],
            "experiences": [x.to_dict() for x in self.experiences],
            "projects": [p.to_dict() for p in self.projects],
            "contact_info": self.contact_info,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Resume":
        return cls(
            file_name=data.get("file_name", ""),
            file_path=data.get("file_path", ""),
            parsed_at=data.get("parsed_at"),
            text_content=data.get("text_content", ""),
            skills=[Skill.from_dict(s) for s in data.get("skills", [])],
            educations=[Education.from_dict(e) for e in data.get("educations", [])],
            experiences=[Experience.from_dict(x) for x in data.get("experiences", [])],
            projects=[Project.from_dict(p) for p in data.get("projects", [])],
            contact_info=data.get("contact_info", {}),
        )

    @property
    def primary_skills(self) -> List[Skill]:
        """Return skills with highest proficiency."""
        return sorted(self.skills, key=lambda s: s.proficiency or 0, reverse=True)[:10]

    @property
    def skill_categories(self) -> dict:
        """Group skills by category."""
        categories: dict = {}
        for skill in self.skills:
            cat = skill.category or "uncategorized"
            categories.setdefault(cat, []).append(skill)
        return categories

    @property
    def summary(self) -> dict:
        """Return a summary of the resume."""
        return {
            "total_skills": len(self.skills),
            "total_educations": len(self.educations),
            "total_experiences": len(self.experiences),
            "total_projects": len(self.projects),
            "skill_categories": {k: len(v) for k, v in self.skill_categories.items()},
        }