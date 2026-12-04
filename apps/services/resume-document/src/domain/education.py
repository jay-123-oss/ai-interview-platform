"""Education entity extracted from a resume."""
from __future__ import annotations


class Education:
    """An education entry extracted from a resume."""
    def __init__(
        self,
        institution: str,
        degree: Optional[str] = None,
        field_of_study: Optional[str] = None,
        graduation_year: Optional[int] = None,
        gpa: Optional[float] = None,
        honors: Optional[str] = None,
    ):
        self.institution = institution
        self.degree = degree
        self.field_of_study = field_of_study
        self.graduation_year = graduation_year
        self.gpa = gpa
        self.honors = honors

    def to_dict(self) -> dict:
        return {
            "institution": self.institution,
            "degree": self.degree,
            "field_of_study": self.field_of_study,
            "graduation_year": self.graduation_year,
            "gpa": self.gpa,
            "honors": self.honors,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Education:
        return cls(
            institution=data.get("institution", ""),
            degree=data.get("degree"),
            field_of_study=data.get("field_of_study"),
            graduation_year=data.get("graduation_year"),
            gpa=data.get("gpa"),
            honors=data.get("honors"),
        )