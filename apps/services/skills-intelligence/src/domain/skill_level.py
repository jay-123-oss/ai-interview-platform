"""Skill level assessment models for the Skills Intelligence Agent."""
from __future__ import annotations

from enum import Enum
from typing import Optional


class SkillLevel(str, Enum):
    """Three-level skill assessment: claimed vs demonstrated vs verified."""
    CLAIMED = "claimed"
    DEMONSTRATED = "demonstrated"
    VERIFIED = "verified"


class ProficiencyLevel(str, Enum):
    """Proficiency scale for skill assessment."""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class SkillCategory(str, Enum):
    """Categories of skills for assessment."""
    PROGRAMMING = "programming"
    DATABASE = "database"
    CLOUD = "cloud"
    ML_FRAMEWORK = "ml_framework"
    DATA_ANALYSIS = "data_analysis"
    DEVOPS = "devops"
    VERSION_CONTROL = "version_control"
    CI_CD = "ci_cd"
    BACKEND = "backend"
    ML_TOOLS = "ml_tools"
    SOFT_SKILLS = "soft_skills"
    UNSPECIFIED = "unspecified"