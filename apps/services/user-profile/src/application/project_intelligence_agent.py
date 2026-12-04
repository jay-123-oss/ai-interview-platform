from fastapi import APIRouter
from src.domain.candidate_profile import ProjectEntry
from src.domain.intelligence_profile import IntelligenceProfile
from typing import List, Dict, Any

router = APIRouter(prefix="/v1/projects", tags=["projects"])

@router.post("/analyze", summary="Analyze candidate projects and extract technical contributions")
async def analyze_projects(
    projects_data: List[Dict[str, Any]],
    user_id: str,
):
    """Project Intelligence Agent - analyze projects and extract technical contributions"""
    project_profiles = []
    technical_contributions = {}
    architecture_analysis = {}
    achievement_metrics = []
    project_skill_mapping = {}
    
    for proj_data in projects_data:
        # Create project entry
        proj = ProjectEntry(
            name=proj_data.get("name", ""),
            description=proj_data.get("description", ""),
            technologies=proj_data.get("technologies", []),
            role=proj_data.get("role", ""),
            start_date=proj_data.get("start_date", ""),
            end_date=proj_data.get("end_date"),
            link=proj_data.get("link"),
            achievements=proj_data.get("achievements", []),
        )
        project_profiles.append(proj)
        
        # Extract technical contributions
        for tech in proj.technologies:
            if tech not in technical_contributions:
                technical_contributions[tech] = []
            technical_contributions[tech].append({
                "project": proj.name,
                "role": proj.role,
                "contribution_level": "core" if tech in proj.technologies[:3] else "supporting",
            })
        
        # Architecture analysis
        arch = proj_data.get("architecture", {})
        architecture_analysis[proj.name] = {
            "pattern": arch.get("pattern", "unknown"),
            "scale": arch.get("scale", "unknown"),
            "components": arch.get("components", []),
        }
        
        # Achievement metrics
        achievements = proj.achievements
        achievement_metrics.append({
            "project": proj.name,
            "metrics": achievements,
            " quantifiable": len([m for m in achievements if any(c.isdigit() for c in m)]) / max(len(achievements), 1),
        })
        
        # Project-to-skill mapping
        for tech in proj.technologies:
            if tech not in project_skill_mapping:
                project_skill_mapping[tech] = []
            project_skill_mapping[tech].append({
                "project": proj.name,
                "contributor": proj.role,
            })
    
    return {
        "project_profiles": project_profiles,
        "technical_contributions": technical_contributions,
        "architecture_analysis": architecture_analysis,
        "achievement_metrics": achievement_metrics,
        "project_skill_mapping": project_skill_mapping,
    }
