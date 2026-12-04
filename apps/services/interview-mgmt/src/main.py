"""interview-mgmt service: Persistent interview sessions, turn state, pause/resume, and adaptive Q&A."""

from __future__ import annotations

import json
import uuid
from typing import Literal, Optional

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from shared_python.agent_runtime import Guardrails
from shared_python.db import check_db_health, get_conn
from shared_python.llm_gateway import LLMGateway
from shared_python.security import UserContext, get_current_user, require_owner

app = FastAPI(title="interview-mgmt", version="1.0.0")
_llm = LLMGateway()

DIFFICULTY_ORDER = ["foundation", "beginner", "intermediate", "advanced", "expert"]


class StartInterviewRequest(BaseModel):
    candidate_profile_id: Optional[str] = None
    job_role: str = Field(min_length=2)
    interview_type: Literal[
        "technical", "hr", "behavioral", "coding", "dsa",
        "system_design", "project_deep_dive", "resume_based",
        "company_specific", "mock", "mixed",
    ] = "technical"
    personality: Literal[
        "balanced", "friendly", "deep_technical", "strict_respectful",
        "startup", "senior_engineer", "hr",
    ] = "balanced"
    initial_difficulty: Literal[
        "foundation", "beginner", "intermediate", "advanced", "expert"
    ] = "intermediate"


class SubmitAnswerRequest(BaseModel):
    answer: str = Field(min_length=1)


class CodingSubmissionRequest(BaseModel):
    language: str = Field(min_length=1)
    code: str = Field(min_length=1)
    explanation: str = ""


class SystemDesignSubmissionRequest(BaseModel):
    requirements: list[str] = Field(default_factory=list)
    components: list[str] = Field(default_factory=list)
    database_design: str = ""
    api_design: str = ""
    scaling_and_tradeoffs: str = ""


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "interview-mgmt"}


@app.get("/readyz")
def readyz() -> dict:
    db_ok = check_db_health()
    return {
        "status": "ready" if db_ok else "degraded",
        "service": "interview-mgmt",
        "depends": {"postgres": db_ok},
    }


@app.post("/v1/interviews", status_code=status.HTTP_201_CREATED)
async def start_interview(
    req: StartInterviewRequest,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    with get_conn() as conn:
        if req.candidate_profile_id:
            prof = conn.execute(
                "SELECT id::text, user_id::text FROM candidate_profiles WHERE id = %s::uuid",
                (req.candidate_profile_id,),
            ).fetchone()
            if not prof:
                raise HTTPException(status_code=404, detail="Candidate profile not found")
            require_owner(prof["user_id"], current_user)
            profile_id = prof["id"]
        else:
            prof = conn.execute(
                "SELECT id::text FROM candidate_profiles WHERE user_id = %s::uuid ORDER BY created_at DESC LIMIT 1",
                (current_user.user_id,),
            ).fetchone()
            if not prof:
                prof = conn.execute(
                    "INSERT INTO candidate_profiles (user_id, candidate_id) VALUES (%s::uuid, %s) RETURNING id::text",
                    (current_user.user_id, f"cand_{uuid.uuid4().hex[:12]}"),
                ).fetchone()
            profile_id = prof["id"]

        intro_question = (
            f"Hello! I'm your AI interviewer ({req.personality} style) for the {req.job_role} "
            f"{req.interview_type.replace('_', ' ')} interview. To get started, could you briefly "
            "introduce a recent technical project you owned and the hardest engineering trade-off you made?"
        )

        sess = conn.execute(
            """
            INSERT INTO interview_sessions (
                candidate_id, user_id, session_type, interview_type, personality,
                current_difficulty, status, scheduled_at, started_at, topics_covered
            ) VALUES (
                %s::uuid, %s::uuid, %s, %s, %s,
                %s, 'in_progress', NOW(), NOW(), %s::jsonb
            )
            RETURNING id::text, candidate_id::text, user_id::text, interview_type,
                      personality, current_difficulty, status, created_at
            """,
            (
                profile_id,
                current_user.user_id,
                req.interview_type,
                req.interview_type,
                req.personality,
                req.initial_difficulty,
                json.dumps([req.job_role]),
            ),
        ).fetchone()
        session_id = sess["id"]

        conn.execute(
            """
            INSERT INTO interview_turns (
                session_id, turn_index, speaker, question_type, topic, difficulty, content
            ) VALUES (%s::uuid, 0, 'interviewer', %s, %s, %s, %s)
            """,
            (session_id, req.interview_type, "introduction", req.initial_difficulty, intro_question),
        )

    return {
        "session": dict(sess),
        "opening_question": intro_question,
    }


def _get_owned_session(session_id: str, current_user: UserContext) -> dict:
    with get_conn() as conn:
        sess = conn.execute(
            """
            SELECT id::text, candidate_id::text, user_id::text, interview_type,
                   personality, current_difficulty, status, topics_covered, total_questions
            FROM interview_sessions
            WHERE id = %s::uuid
            """,
            (session_id,),
        ).fetchone()
    if not sess:
        raise HTTPException(status_code=404, detail="Interview session not found")
    require_owner(sess["user_id"], current_user)
    return dict(sess)


@app.post("/v1/interviews/{session_id}/answer")
async def submit_answer(
    session_id: str,
    req: SubmitAnswerRequest,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    sess = _get_owned_session(session_id, current_user)
    if sess["status"] != "in_progress":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot submit answer when session status is '{sess['status']}'",
        )

    Guardrails.enforce_safe_input(req.answer, block_on_detection=False)

    with get_conn() as conn:
        last_turn = conn.execute(
            """
            SELECT COALESCE(MAX(turn_index), 0) AS max_idx
            FROM interview_turns WHERE session_id = %s::uuid
            """,
            (session_id,),
        ).fetchone()
        next_idx = int(last_turn["max_idx"]) + 1

        words = len(req.answer.split())
        cur_diff = sess["current_difficulty"]
        idx = DIFFICULTY_ORDER.index(cur_diff) if cur_diff in DIFFICULTY_ORDER else 2
        if words >= 30 and idx < len(DIFFICULTY_ORDER) - 1:
            new_diff = DIFFICULTY_ORDER[idx + 1]
            action = "deep_dive"
        elif words < 10 and idx > 0:
            new_diff = DIFFICULTY_ORDER[idx - 1]
            action = "step_down"
        else:
            new_diff = cur_diff
            action = "follow_up"

        analysis = {"word_count": words, "action": action, "difficulty": new_diff}
        conn.execute(
            """
            INSERT INTO interview_turns (
                session_id, turn_index, speaker, question_type, difficulty, content, answer_analysis
            ) VALUES (%s::uuid, %s, 'candidate', %s, %s, %s, %s::jsonb)
            """,
            (session_id, next_idx, sess["interview_type"], cur_diff, req.answer, json.dumps(analysis)),
        )

        # Generate contextual follow-up via LLMGateway
        llm_resp = await _llm.complete(
            messages=[
                {
                    "role": "system",
                    "content": (
                        f"You are an AI interviewer ({sess['personality']} style) conducting a "
                        f"{sess['interview_type']} interview at {new_diff} difficulty. "
                        "Ask one concise, natural follow-up question grounded in the candidate's answer."
                    ),
                },
                {"role": "user", "content": req.answer},
            ],
            tier="balanced",
        )
        followup_q = (
            llm_resp.content
            if llm_resp.provider != "local_fallback"
            else (
                f"Building on what you shared ({req.answer[:60]}...), "
                f"at the {new_diff} level, what edge cases or failure modes would you handle first?"
            )
        )

        conn.execute(
            """
            INSERT INTO interview_turns (
                session_id, turn_index, speaker, question_type, difficulty, content
            ) VALUES (%s::uuid, %s, 'interviewer', %s, %s, %s)
            """,
            (session_id, next_idx + 1, sess["interview_type"], new_diff, followup_q),
        )
        conn.execute(
            """
            UPDATE interview_sessions
            SET current_difficulty = %s, total_questions = total_questions + 1
            WHERE id = %s::uuid
            """,
            (new_diff, session_id),
        )

    return {
        "session_id": session_id,
        "action": action,
        "difficulty": new_diff,
        "next_question": followup_q,
        "analysis": analysis,
    }


@app.post("/v1/interviews/{session_id}/pause")
def pause_interview(session_id: str, current_user: UserContext = Depends(get_current_user)) -> dict:
    _get_owned_session(session_id, current_user)
    with get_conn() as conn:
        conn.execute(
            "UPDATE interview_sessions SET status = 'paused' WHERE id = %s::uuid",
            (session_id,),
        )
    return {"session_id": session_id, "status": "paused"}


@app.post("/v1/interviews/{session_id}/resume")
def resume_interview(session_id: str, current_user: UserContext = Depends(get_current_user)) -> dict:
    _get_owned_session(session_id, current_user)
    with get_conn() as conn:
        conn.execute(
            "UPDATE interview_sessions SET status = 'in_progress' WHERE id = %s::uuid",
            (session_id,),
        )
    return {"session_id": session_id, "status": "in_progress"}


@app.post("/v1/interviews/{session_id}/end")
def end_interview(session_id: str, current_user: UserContext = Depends(get_current_user)) -> dict:
    _get_owned_session(session_id, current_user)
    with get_conn() as conn:
        conn.execute(
            "UPDATE interview_sessions SET status = 'completed', completed_at = NOW() WHERE id = %s::uuid",
            (session_id,),
        )
    return {"session_id": session_id, "status": "completed"}


@app.get("/v1/interviews/{session_id}")
def get_interview(session_id: str, current_user: UserContext = Depends(get_current_user)) -> dict:
    sess = _get_owned_session(session_id, current_user)
    with get_conn() as conn:
        turns = conn.execute(
            """
            SELECT turn_index, speaker, question_type, topic, difficulty, content, answer_analysis, created_at
            FROM interview_turns
            WHERE session_id = %s::uuid
            ORDER BY turn_index ASC
            """,
            (session_id,),
        ).fetchall()
    return {"session": sess, "turns": [dict(t) for t in turns]}


@app.post("/v1/interviews/{session_id}/code")
def submit_coding_solution(
    session_id: str,
    req: CodingSubmissionRequest,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    """Record coding submission and static safety/complexity notes without executing untrusted code."""
    sess = _get_owned_session(session_id, current_user)
    if sess["status"] != "in_progress":
        raise HTTPException(status_code=400, detail="Session is not in_progress")

    unsafe_patterns = ("os.system", "subprocess", "eval(", "exec(", "rm -rf")
    flagged = [p for p in unsafe_patterns if p in req.code]
    analysis = {
        "language": req.language,
        "line_count": len(req.code.splitlines()),
        "unsafe_patterns_flagged": flagged,
        "sandbox_execution": "STATIC_ONLY_NO_UNTRUSTED_EXEC",
    }
    with get_conn() as conn:
        last_turn = conn.execute(
            "SELECT COALESCE(MAX(turn_index), 0) AS max_idx FROM interview_turns WHERE session_id = %s::uuid",
            (session_id,),
        ).fetchone()
        next_idx = int(last_turn["max_idx"]) + 1
        conn.execute(
            """
            INSERT INTO interview_turns (
                session_id, turn_index, speaker, question_type, topic, difficulty, content, answer_analysis
            ) VALUES (%s::uuid, %s, 'candidate', 'coding', %s, %s, %s, %s::jsonb)
            """,
            (
                session_id,
                next_idx,
                req.language,
                sess["current_difficulty"],
                f"[{req.language}]\n{req.code}\n\nExplanation: {req.explanation}",
                json.dumps(analysis),
            ),
        )
    return {"session_id": session_id, "analysis": analysis}


@app.post("/v1/interviews/{session_id}/system-design")
def submit_system_design(
    session_id: str,
    req: SystemDesignSubmissionRequest,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    sess = _get_owned_session(session_id, current_user)
    if sess["status"] != "in_progress":
        raise HTTPException(status_code=400, detail="Session is not in_progress")

    analysis = {
        "components_count": len(req.components),
        "has_db_design": bool(req.database_design.strip()),
        "has_api_design": bool(req.api_design.strip()),
        "has_tradeoffs": bool(req.scaling_and_tradeoffs.strip()),
    }
    with get_conn() as conn:
        last_turn = conn.execute(
            "SELECT COALESCE(MAX(turn_index), 0) AS max_idx FROM interview_turns WHERE session_id = %s::uuid",
            (session_id,),
        ).fetchone()
        next_idx = int(last_turn["max_idx"]) + 1
        conn.execute(
            """
            INSERT INTO interview_turns (
                session_id, turn_index, speaker, question_type, topic, difficulty, content, answer_analysis
            ) VALUES (%s::uuid, %s, 'candidate', 'system_design', 'architecture', %s, %s, %s::jsonb)
            """,
            (
                session_id,
                next_idx,
                sess["current_difficulty"],
                json.dumps(req.model_dump()),
                json.dumps(analysis),
            ),
        )
    return {"session_id": session_id, "analysis": analysis}
