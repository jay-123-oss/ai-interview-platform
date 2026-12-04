"""PDF resume parser and shared structured entity extractor."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import List, Optional

import pdfplumber

from ..domain.education import Education
from ..domain.experience import Experience
from ..domain.project import Project
from ..domain.resume import Resume, Skill


class PDFResumeParser:
    """Parse PDF resumes and extract structured data."""

    def parse(self, file_path: str) -> Resume:
        with pdfplumber.open(file_path) as pdf:
            parts = []
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    parts.append(page_text)
        text_content = "\n".join(parts)
        resume = Resume(
            file_name=file_path.rsplit("/", 1)[-1],
            file_path=file_path,
            parsed_at=datetime.now(timezone.utc),
            text_content=text_content.strip(),
        )
        return self._extract_entities(resume)

    def _extract_entities(self, resume: Resume) -> Resume:
        text = resume.text_content
        resume.skills = self._extract_skills(text)
        resume.educations = self._extract_education(text)
        resume.experiences = self._extract_experience(text)
        resume.projects = self._extract_projects(text)
        resume.contact_info = self._extract_contact_info(text)
        return resume

    def _categorize_skill(self, keyword: str) -> str:
        kw = keyword.lower()
        if kw in {"python", "java", "javascript", "typescript", "c++", "c#", "go", "rust"}:
            return "programming"
        if kw in {"sql", "postgresql", "mysql", "mongodb", "redis", "elasticsearch"}:
            return "databases"
        if kw in {"docker", "kubernetes", "aws", "gcp", "azure", "jenkins", "ci/cd", "git"}:
            return "devops_cloud"
        if kw in {"tensorflow", "pytorch", "scikit-learn", "pandas", "numpy", "machine learning", "deep learning", "ai", "nlp"}:
            return "ai_ml"
        return "general"

    def _extract_skills(self, text: str) -> List[Skill]:
        skill_keywords = [
            "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
            "sql", "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
            "docker", "kubernetes", "aws", "gcp", "azure", "fastapi", "react", "next.js",
            "tensorflow", "pytorch", "scikit-learn", "pandas", "numpy",
            "git", "jenkins", "ci/cd", "rest api", "grpc", "nats",
            "machine learning", "deep learning", "ai", "nlp",
        ]
        text_lower = text.lower()
        seen: set[str] = set()
        skills: List[Skill] = []
        for keyword in skill_keywords:
            if keyword in text_lower and keyword not in seen:
                seen.add(keyword)
                proficiency = 0.7
                if f"expert in {keyword}" in text_lower:
                    proficiency = 0.9
                elif f"proficient in {keyword}" in text_lower:
                    proficiency = 0.8
                elif f"familiar with {keyword}" in text_lower:
                    proficiency = 0.5
                skills.append(
                    Skill(
                        name=keyword,
                        proficiency=proficiency,
                        category=self._categorize_skill(keyword),
                    )
                )
        return skills

    def _extract_education(self, text: str) -> List[Education]:
        educations: List[Education] = []
        lines = text.split("\n")
        in_education = False
        current: Optional[dict] = None
        for line in lines:
            s = line.strip()
            if any(k in s.lower() for k in ["education", "academic background"]):
                in_education = True
                current = {}
                continue
            if in_education and current is not None:
                if not s or any(k in s.lower() for k in ["experience", "projects", "skills"]):
                    if current.get("institution"):
                        educations.append(Education.from_dict(current))
                    in_education = False
                    current = None
                    continue
                if not current.get("institution") and len(s) > 2:
                    current["institution"] = s
                elif not current.get("degree"):
                    current["degree"] = s
                elif not current.get("graduation_year"):
                    yr = self._extract_year(s)
                    if yr:
                        current["graduation_year"] = yr
                    elif current.get("field_of_study") is None:
                        current["field_of_study"] = s
        if current and current.get("institution"):
            educations.append(Education.from_dict(current))
        return educations

    def _extract_experience(self, text: str) -> List[Experience]:
        experiences: List[Experience] = []
        lines = text.split("\n")
        in_exp = False
        for line in lines:
            s = line.strip()
            if "experience" in s.lower() and len(s) < 40:
                in_exp = True
                continue
            if in_exp:
                if not s or any(k in s.lower() for k in ["education", "projects", "skills"]):
                    in_exp = False
                    continue
                if " at " in s.lower():
                    parts = re.split(r"\s+at\s+", s, maxsplit=1, flags=re.IGNORECASE)
                    experiences.append(Experience(title=parts[0].strip(), company=parts[1].strip()))
        return experiences

    def _extract_projects(self, text: str) -> List[Project]:
        projects: List[Project] = []
        lines = text.split("\n")
        in_proj = False
        for line in lines:
            s = line.strip()
            if "project" in s.lower() and len(s) < 40:
                in_proj = True
                continue
            if in_proj:
                if not s or any(k in s.lower() for k in ["education", "experience", "skills"]):
                    in_proj = False
                    continue
                if ":" in s:
                    name, desc = s.split(":", 1)
                    projects.append(Project(name=name.strip(" -*"), description=desc.strip()))
        return projects

    def _extract_contact_info(self, text: str) -> dict:
        email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
        phone_match = re.search(r"(\+?\d[\d\s\-()]{7,15}\d)", text)
        return {
            "email": email_match.group(0) if email_match else None,
            "phone": phone_match.group(0).strip() if phone_match else None,
        }

    def _extract_year(self, text: str) -> Optional[int]:
        match = re.search(r"\b(19\d{2}|20\d{2})\b", text)
        return int(match.group(1)) if match else None
