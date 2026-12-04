"""Experience entity extracted from a resume."""
from __future__ import annotations


class Experience:
    """A work experience entry extracted from a resume."""
    def __init__(
        self,
        company: str,
        title: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        current: bool = False,
        responsibilities: Optional[list] = None,
        achievements: Optional[list] = None,
    ):
        self.company = company
        self.title = title
        self.start_date = start_date
        self.end_date = end_date
        self.current = current
        self.responsibilities = responsibilities or []
        self.achievements = achievements or []

    def to_dict(self) -> dict:
        return {
            "company": self.company,
            "title": self.title,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "current": self.current,
            "responsibilities": self.responsibilities,
            "achievements": self.achievements,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Experience:
        return cls(
            company=data.get("company", ""),
            title=data.get("title", ""),
            start_date=data.get("start_date"),
            end_date=data.get("end_date"),
            current=data.get("current", False),
            responsibilities=data.get("responsibilities", []),
            achievements=data.get("achievements", []),
        )