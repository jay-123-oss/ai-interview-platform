from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime
from .candidate_profile import SkillEntry

class SkillVerificationStatus(BaseModel):
    skill_name: str
    claimed: bool
    demonstrated: bool  # from interview performance
    verified: bool  # from evidence/confirmation
    confidence: float = Field(..., ge=0.0, le=1.0, description="Overall confidence 0-1")
    source: str = Field(..., description="claimed|demonstrated|verified|evidence")
    last_assessed: datetime = Field(default_factory=datetime.utcnow)

class GapAnalysis(BaseModel):
    missing_skills: List[str] = Field(default_factory=list, description="Skills required for target role but not present")
    skill_gaps: Dict[str, float] = Field(default_factory=dict, description="Skill name -> gap severity 0-1")
    education_gaps: List[str] = Field(default_factory=list, description="Missing qualifications")
    experience_gaps: List[str] = Field(default_factory=list, description="Missing years/experience levels")

class IntelligenceProfile(BaseModel):
    user_id: str
    skill_verification: Dict[str, SkillVerificationStatus] = Field(default_factory=dict)
    gap_analysis: GapAnalysis = Field(default_factory=GapAnalysis)
    skill_categories: Dict[str, List[SkillEntry]] = Field(default_factory=dict)
    strengths: List[str] = Field(default_factory=list, description="Identified strength areas")
    development_areas: List[str] = Field(default_factory=list, description="Areas for growth")
    profile_completeness: float = Field(0.0, ge=0.0, le=1.0, description="0-1 completeness score")
    last_updated: datetime = Field(default_factory=datetime.utcnow)
