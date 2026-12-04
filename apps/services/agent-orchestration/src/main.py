"""agent-orchestration service — Master Orchestrator with LangGraph & AgentRegistry."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import Depends, FastAPI
from pydantic import BaseModel, Field

from shared_python.agent_runtime import AgentMetadata, AgentRegistry
from shared_python.db import check_db_health
from shared_python.security import UserContext, get_current_user

from .graph import interview_graph

app = FastAPI(title="agent-orchestration", version="1.0.0")

agent_registry = AgentRegistry()

# Register core specialized logical agents (Part 5)
_DEFAULT_AGENTS = [
    ("candidate.profile", "Candidate Profile Agent", "user-profile", "Consolidate candidate profile"),
    ("candidate.resume", "Resume Intelligence Agent", "resume-document", "Parse and structure resumes"),
    ("candidate.skills", "Skills Intelligence Agent", "skills-intelligence", "Verify claimed/demonstrated/verified skills"),
    ("research.company", "Company Research Agent", "research", "Gather authorized company intelligence"),
    ("rag.retrieval", "Agentic RAG Agent", "knowledge-rag", "Hybrid retrieval with citation verification"),
    ("interview.strategy", "Interview Strategy Agent", "agent-orchestration", "Build interview blueprint"),
    ("interview.adaptive", "Adaptive Question Agent", "agent-orchestration", "Generate contextual follow-ups"),
    ("interview.difficulty", "Difficulty Calibration Agent", "agent-orchestration", "Adjust difficulty on evidence"),
    ("evaluation.answer", "Technical Answer Evaluator", "evaluation", "Rubric-based evidence evaluation"),
    ("career.coach", "AI Career Coach", "career-intel", "Generate improvement roadmap"),
]
for aid, name, svc, purpose in _DEFAULT_AGENTS:
    agent_registry.register(
        AgentMetadata(agent_id=aid, name=name, host_service=svc, purpose=purpose)
    )


class TurnStepRequest(BaseModel):
    session_id: str
    job_role: str = "Software Engineer"
    interview_type: str = "technical"
    personality: str = "balanced"
    difficulty: str = "intermediate"
    turn_index: int = 0
    last_question: str = ""
    candidate_answer: str
    topics_covered: list[str] = Field(default_factory=list)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "agent-orchestration"}


@app.get("/readyz")
def readyz() -> dict:
    db_ok = check_db_health()
    return {
        "status": "ready" if db_ok else "degraded",
        "service": "agent-orchestration",
        "depends": {"postgres": db_ok},
    }


@app.get("/agents")
def list_agents() -> dict:
    return {
        "count": len(agent_registry.list_all()),
        "agents": [
            {
                "agent_id": a.agent_id,
                "name": a.name,
                "version": a.version,
                "host_service": a.host_service,
                "purpose": a.purpose,
            }
            for a in agent_registry.list_all()
        ],
    }


@app.post("/v1/orchestrate/turn")
def orchestrate_interview_turn(
    req: TurnStepRequest,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    """Execute one adaptive interview turn via LangGraph with checkpointing."""
    config = {"configurable": {"thread_id": f"{current_user.user_id}:{req.session_id}"}}
    result = interview_graph.invoke(
        {
            "session_id": req.session_id,
            "job_role": req.job_role,
            "interview_type": req.interview_type,
            "personality": req.personality,
            "difficulty": req.difficulty,
            "turn_index": req.turn_index,
            "last_question": req.last_question,
            "candidate_answer": req.candidate_answer,
            "topics_covered": req.topics_covered,
            "answer_quality": 0.5,
            "missing_details": [],
            "next_action": "follow_up",
            "next_question": "",
        },
        config=config,
    )
    return {
        "session_id": req.session_id,
        "difficulty": result["difficulty"],
        "answer_quality": result["answer_quality"],
        "missing_details": result["missing_details"],
        "next_action": result["next_action"],
        "next_question": result["next_question"],
    }
