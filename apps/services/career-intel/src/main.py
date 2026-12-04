"""career-intel service — AI Career Coach Agent.

Provides personalized career recommendations, learning roadmaps, and professional
development guidance based on candidate profile, performance analytics, and market data.
"""

from fastapi import Depends, FastAPI, HTTPException
from typing import Optional, Dict
import json

from shared_python.db import check_db_health, get_conn
from shared_python.security import UserContext, get_current_user

app = FastAPI(title="career-intel", version="1.0.0")

@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "career-intel"}

@app.get("/readyz")
def readyz() -> dict:
    db_ok = check_db_health()
    return {"status": "ready" if db_ok else "degraded", "service": "career-intel", "depends": ["postgres", "redis", "nats"]}


@app.post("/career/coach", summary="Provide personalized career coaching and persist roadmap")
async def career_coaching(
    candidate_profile: dict,
    performance_analytics: dict,
    career_goals: Optional[dict] = None,
    market_data: Optional[dict] = None,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    """Provide personalized career recommendations and learning roadmaps."""
    
    # Analyze candidate profile
    profile = candidate_profile.get("intelligence_profile", {})
    skill_gaps = profile.get("gap_analysis", {}).get("missing_skills", [])
    strengths = profile.get("strengths", [])
    
    # Analyze performance history
    score_history = performance_analytics.get("score_history", [])
    trend = calculate_improvement_trend(score_history)
    
    # If career goals provided, use them; otherwise infer from profile
    goals = career_goals or infer_career_goals(profile, skill_gaps)
    
    # Generate recommendations
    recommendations = generate_role_recommendations(
        goals, skill_gaps, strengths, market_data
    )
    
    # Generate learning roadmap
    roadmap = generate_learning_roadmap(skill_gaps, goals, performance_analytics)
    
    # Generate interview preparation guide
    interview_guide = generate_interview_guide(goals, skill_gaps)
    
    # Salary benchmarking
    salary_benchmarks = benchmark_salaries(goals, market_data)
    
    # Training recommendations
    training = recommend_training(skill_gaps, goals)
    
    # Networking suggestions
    networking = suggest_networking(goals, profile)
    
    result = {
        "career_recommendations": recommendations,
        "skill_gap_analysis": {
            "prioritized_skills": skill_gaps[:10],  # top 10 gaps
            "gap_severity": {s: 0.8 for s in skill_gaps[:10]},  # placeholder
        },
        "learning_roadmap": roadmap,
        "interview_preparation_guide": interview_guide,
        "salary_benchmarking": salary_benchmarks,
        "professional_development_plan": generate_dev_plan(roadmap, goals),
        "training_recommendations": training,
        "networking_suggestions": networking,
    }
    
    # Persist coaching roadmap to PostgreSQL
    target_role = (goals.get("target_roles") or ["Software Engineer"])[0]
    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO career_roadmaps (user_id, target_role, skill_gaps, roadmap)
            VALUES (%s::uuid, %s, %s::jsonb, %s::jsonb)
            RETURNING id::text, created_at
            """,
            (current_user.user_id, target_role, json.dumps(skill_gaps), json.dumps(result)),
        ).fetchone()
    result["roadmap_id"] = row["id"]
    return result


@app.get("/v1/career/roadmaps")
def list_roadmaps(current_user: UserContext = Depends(get_current_user)) -> dict:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id::text, target_role, skill_gaps, roadmap, created_at
            FROM career_roadmaps
            WHERE user_id = %s::uuid
            ORDER BY created_at DESC
            """,
            (current_user.user_id,),
        ).fetchall()
    return {"roadmaps": [dict(r) for r in rows]}


def calculate_improvement_trend(score_history: list) -> dict:
    """Calculate improvement trend from score history."""
    if len(score_history) < 2:
        return {"trend": "stable", "rate": 0, "baseline": score_history[0] if score_history else 0, "projected": None}
    
    # Simple linear trend
    n = len(score_history)
    first = score_history[0]
    last = score_history[-1]
    
    # Calculate slope
    slope = (last - first) / (n - 1) if n > 1 else 0
    
    # Determine trend direction
    if slope > 5:
        trend = "rapid_improvement"
    elif slope > 2:
        trend = "steady_improvement"
    elif slope > -2:
        trend = "stable"
    elif slope > -5:
        trend = " gradual_decline"
    else:
        trend = "rapid_decline"
    
    # Project next score (simple extrapolation)
    projected = last + slope if n > 1 else None
    
    return {
        "trend": trend,
        "rate": round(slope, 2),
        "baseline": first,
        "final": last,
        "sessions": n,
        "projected_next": round(projected, 2) if projected else None,
    }


def infer_career_goals(profile: dict, skill_gaps: list) -> dict:
    """Infer career goals from candidate profile."""
    preferred_technologies = profile.get("preferred_technologies", [])
    target_roles = profile.get("target_roles", [])
    experience_years = profile.get("experience_years", 0)

    if "python" in preferred_technologies or "javascript" in preferred_technologies:
        sector = "software_engineering"
    elif "data" in preferred_technologies:
        sector = "data_science_ai"
    else:
        sector = "cloud_engineering"
    
    return {
        "inferred_sector": sector,
        "target_roles": target_roles or ["software_engineer", "senior_engineer"],
        "experience_target": "senior" if experience_years >= 5 else "mid_level",
        "preferred_technologies": preferred_technologies[:5],
    }


def generate_role_recommendations(goals: dict, skill_gaps: list, strengths: list, market_data: dict = None) -> list:
    """Generate targeted job role recommendations."""
    sector = goals.get("inferred_sector", "software_engineering")
    target_roles = goals.get("target_roles", [])
    
    # In production, would query job market API
    # For now, generate based on sector
    if sector == "software_engineering":
        roles = [
            {"role": "Software Engineer", "seniority": "mid", "match_score": 0.85},
            {"role": "Senior Software Engineer", "seniority": "senior", "match_score": 0.72},
            {"role": "Technical Lead", "seniority": "lead", "match_score": 0.65},
        ]
    elif sector == "data_science_ai":
        roles = [
            {"role": "Data Scientist", "seniority": "mid", "match_score": 0.88},
            {"role": "ML Engineer", "seniority": "mid", "match_score": 0.81},
            {"role": "AI Specialist", "seniority": "senior", "match_score": 0.75},
        ]
    else:
        roles = [
            {"role": "Software Engineer", "seniority": "mid", "match_score": 0.80},
        ]
    
    # Adjust match scores based on skill gaps and strengths
    for role in roles:
        gap_penalty = min(0.1 * len(skill_gaps), 0.3)
        strength_bonus = min(0.05 * len(strengths), 0.2)
        role["match_score"] = round(max(0.0, role["match_score"] - gap_penalty + strength_bonus), 2)
    
    return roles


def generate_learning_roadmap(skill_gaps: list, goals: dict, performance_analytics: dict) -> dict:
    """Generate structured learning roadmap."""
    prioritized = skill_gaps[:10]  # top 10 gaps
    
    # Create learning modules for each skill
    modules = {}
    for skill in prioritized:
        modules[skill] = {
            "priority": prioritized.index(skill) + 1,
            "estimated_hours": estimate_learning_hours(skill),
            "resources": get_learning_resources(skill),
            "milestones": get_milestones(skill),
            "assessment": get_assessment_method(skill),
        }
    
    # Order by priority and dependency
    roadmap = {
        "priority_skills": prioritized,
        "modules": modules,
        "total_estimated_hours": sum(m["estimated_hours"] for m in modules.values()),
        "duration_weeks": max(1, sum(m["estimated_hours"] for m in modules.values()) / 40),  # 40h/week
        "starting_skills": prioritized[:3],  # start with top 3
        "review_cycles": 3,  # 3 review/checkpoint cycles
    }
    
    return roadmap


def estimate_learning_hours(skill: str) -> int:
    """Estimate hours needed to learn a skill."""
    # Simplified heuristics based on skill
    skill_hours = {
        "python": 40,
        "javascript": 40,
        "typescript": 20,
        "aws": 60,
        "docker": 30,
        "kubernetes": 60,
        "machine learning": 80,
        "ai": 100,
        "system design": 40,
        "algorithms": 60,
    }
    return skill_hours.get(skill, 50)  # default 50 hours


def get_learning_resources(skill: str) -> list:
    """Get recommended learning resources for a skill."""
    resources_map = {
        "python": [
            {"type": "course", "name": "Python Crash Course", "platform": " Udemy"},
            {"type": "documentation", "name": "Python Docs", "platform": "docs.python.org"},
        ],
        "javascript": [
            {"type": "course", "name": "JavaScript: The Complete Guide", "platform": "Udemy"},
            {"type": "documentation", "name": "MDN Web Docs", "platform": "developer.mozilla.org"},
        ],
        "system design": [
            {"type": "book", "name": "Designing Data-Intensive Applications", "platform": "O'Reilly"},
            {"type": "course", "name": "System Design Interview", "platform": "Grokking the Interview"},
        ],
    }
    return resources_map.get(skill, [
        {"type": "course", "name": f"{skill} Fundamentals", "platform": "Udemy/Coursera"},
        {"type": "documentation", "name": f"{skill} Official Docs", "platform": "official-site"}
    ])


def get_milestones(skill: str) -> list:
    """Get milestones for skill mastery."""
    return [
        f"Foundational understanding of {skill}",
        f"Practical application with small project",
        f"Real-world implementation",
        f"Mastery and teaching others",
    ]


def get_assessment_method(skill: str) -> dict:
    """Get assessment method for skill."""
    return {
        "type": "project",
        "description": f"Build a project demonstrating {skill} proficiency",
        "success_criteria": [f"Project deployed", "Code reviewed", "Positive feedback"],
    }


def generate_interview_guide(goals: dict, skill_gaps: list) -> dict:
    """Generate interview preparation guide."""
    target_role = goals.get("target_roles", ["software_engineer"])[0]
    
    return {
        "target_role": target_role,
        "focus_areas": skill_gaps[:5],  # top 5 gaps,
        "practice_questions": 20,
        "study_plan_weeks": max(4, len(skill_gaps) * 2),  # 2 weeks per gap min
        "key_topics": skill_gaps[:5],
        "mock_interview_schedule": {
            "frequency": "weekly",
            "duration_minutes": 60,
            "focus": "full technical + behavioral",
        },
    }


def benchmark_salaries(goals: dict, market_data: dict = None) -> dict:
    """Benchmark expected compensation for target roles."""
    sector = goals.get("inferred_sector", "software_engineering")
    target_role = goals.get("target_roles", ["software_engineer"])[0]
    experience = goals.get("experience_target", "mid_level")
    
    # Salary benchmarks by sector/role/experience
    benchmarks = {
        "software_engineering": {
            "mid": {"min": 120000, "max": 160000, "currency": "USD", "location": "US base"},
            "senior": {"min": 160000, "max": 220000, "currency": "USD", "location": "US base"},
            "lead": {"min": 220000, "max": 300000, "currency": "USD", "location": "US base"},
        },
        "data_science_ai": {
            "mid": {"min": 130000, "max": 180000, "currency": "USD", "location": "US base"},
            "senior": {"min": 180000, "max": 250000, "currency": "USD", "location": "US base"},
        },
    }
    
    sector_benchmarks = benchmarks.get(sector, benchmarks["software_engineering"])
    salary_range = sector_benchmarks.get(experience, sector_benchmarks["mid"])
    
    # Adjust for market data if provided
    if market_data:
        # Apply market adjustments
        pass
    
    return {
        "role": target_role,
        "experience_level": experience,
        "salary_range": salary_range,
        "currency": salary_range.get("currency", "USD"),
        "location_based": salary_range.get("location", "US base"),
        "confidence": "medium",  # based on data availability
    }


def recommend_training(skill_gaps: list, goals: dict) -> list:
    """Recommend training courses and certifications."""
    training = []
    for skill in skill_gaps[:5]:  # top 5 gaps
        resources = get_learning_resources(skill)
        for resource in resources[:2]:  # first 2 resources
            training.append({
                "skill": skill,
                "type": resource["type"],
                "name": resource["name"],
                "platform": resource["platform"],
                "priority": skill_gaps.index(skill) + 1,
            })
    return training


def suggest_networking(goals: dict, profile: dict) -> list:
    """Suggest professional networking opportunities."""
    sector = goals.get("inferred_sector", "software_engineering")
    target_roles = goals.get("target_roles", [])
    
    suggestions = []
    if sector == "software_engineering":
        suggestions = [
            {"type": "community", "name": "Python Software Foundation", "action": "join mailing list"},
            {"type": "community", "name": "Kubernetes Slack", "action": "introduce yourself"},
            {"type": "event", "name": "Local tech meetups", "action": "attend next event"},
            {"type": "platform", "name": "LinkedIn", "action": "connect with recruiters in target role"},
            {"type": "platform", "name": "GitHub", "action": "contribute to open source"},
        ]
    elif sector == "data_science_ai":
        suggestions = [
            {"type": "community", "name": "Kaggle", "action": "join competitions"},
            {"type": "community", "name": "AI Discord servers", "action": "introduce yourself"},
            {"type": "event", "name": "NeurIPS/CVF conferences", "action": "attend if possible"},
            {"type": "platform", "name": "LinkedIn", "action": "connect with AI researchers"},
            {"type": "platform", "name": "Twitter/X", "action": "follow AI thought leaders"},
        ]
    
    # Personalize based on profile
    if profile.get("linkedin_url"):
        suggestions.append({
            "type": "profile",
            "name": "Optimize LinkedIn profile",
            "action": "update headline and about section for target roles",
        })
    
    return suggestions


def generate_dev_plan(roadmap: dict, goals: dict) -> dict:
    """Generate long-term professional development plan."""
    return {
        "phases": [
            {
                "name": "Foundation",
                "duration_weeks": roadmap.get("duration_weeks", 20) // 3,
                "focus": "Core skill development",
                "milestones": roadmap.get("starting_skills", []),
            },
            {
                "name": "Specialization",
                "duration_weeks": roadmap.get("duration_weeks", 20) * 2 // 3,
                "focus": "Advanced topics and projects",
                "milestones": roadmap.get("priority_skills", [])[3:],
            },
            {
                "name": "Professionalization",
                "duration_weeks": roadmap.get("duration_weeks", 20) // 3,
                "focus": "Career transition and negotiation",
                "milestones": ["Job applications", "Interview preparation", "Offer negotiation"],
            },
        ],
        "total_duration_months": roadmap.get("duration_weeks", 20) // 4,
        "checkpoint_interval_weeks": 4,
        "success_metrics": {
            "skills_mastered": len(roadmap.get("priority_skills", [])),
            "roadmap_completion": "100%",
            "interview_success_rate": "80%",
        },
    }
