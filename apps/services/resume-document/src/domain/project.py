"""Project entity extracted from a resume."""
from __future__ import annotations


class Project:
    """A project entry extracted from a resume."""
    def __init__(
        self,
        name: str,
        description: Optional[str] = None,
        technologies: Optional[list] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        link: Optional[str] = None,
    ):
        self.name = name
        self.description = description
        self.technologies = technologies or []
        self.start_date = start_date
        self.end_date = end_date
        self.link = link

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "technologies": self.technologies,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "link": self.link,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Project:
        return cls(
            name=data.get("name", ""),
            description=data.get("description"),
            technologies=data.get("technologies", []),
            start_date=data.get("start_date"),
            end_date=data.get("end_date"),
            link=data.get("link"),
        )