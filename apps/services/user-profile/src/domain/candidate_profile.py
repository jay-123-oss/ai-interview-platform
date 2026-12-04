from pydantic import BaseModel, Field, EmailStr
from typing import Optional, Dict, List, Any
from datetime import datetime

class SkillEntry(BaseModel):
    name: str = Field(..., description="Skill name")
    proficiency: str = Field(..., description="beginner|intermediate|fluent|expert|advanced")
    years: Optional[float] = Field(None, description="Years of experience")
    claimed: bool = Field(True, description="Whether this is claimed or verified")
    evidence: Optional[List[str]] = Field(None, description="Supporting evidence IDs")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score 0-1")
    categories: List[str] = Field(default_factory=list, description="Skill categories")

class EducationEntry(BaseModel):
    degree: str = Field(..., description="e.g., BS, MS, PhD, BTech")
    field_of_study: str = Field(..., description="Major or specialization")
    institution: str = Field(..., description="University/college name")
    graduation_year: int = Field(..., description="Year of graduation")
    cgpa: Optional[float] = Field(None, ge=0.0, le=10.0, description="CGPA if applicable")
    subjects: List[str] = Field(default_factory=list, description="Relevant subjects/courses")
    achievements: List[str] = Field(default_factory=list, description="Awards, honors, projects")

class ExperienceEntry(BaseModel):
    role: str = Field(..., description="Job title")
    company: str = Field(..., description="Company name")
    start_date: str = Field(..., description="ISO date string YYYY-MM-DD")
    end_date: Optional[str] = Field(None, description="ISO date string or 'present")
    technologies: List[str] = Field(default_factory=list, description="Tech stack used")
    responsibilities: List[str] = Field(default_factory=list, description="Key responsibilities")
    achievements: List[str] = Field(default_factory=list, description="Quantified achievements")

class ProjectEntry(BaseModel):
    name: str = Field(..., description="Project name")
    description: str = Field(..., description="Brief description")
    technologies: List[str] = Field(default_factory=list, description="Primary technologies")
    role: str = Field(..., description="Your role/contribution")
    start_date: str = Field(..., description="ISO date string")
    end_date: Optional[str] = Field(None, description="ISO date string or 'present")
    link: Optional[str] = Field(None, description="GitHub/demo URL")
    achievements: List[str] = Field(default_factory=list, description="Quantified results")

class CandidateProfile(BaseModel):
    user_id: str = Field(..., description="UUID string")
    personal_info: Dict[str, Any] = Field(default_factory=dict, description="Name, contact, links")
    education: List[EducationEntry] = Field(default_factory=list)
    experience: List[ExperienceEntry] = Field(default_factory=list)
    projects: List[ProjectEntry] = Field(default_factory=list)
    skills: List[SkillEntry] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=list)
    interview_preferences: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
