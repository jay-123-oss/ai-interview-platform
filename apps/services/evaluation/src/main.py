"""evaluation service — Evidence-based rubric scoring, PostgreSQL persistence, and fairness."""

from __future__ import annotations

import json
import uuid
from typing import Optional

from fastapi import Body, Depends, FastAPI, HTTPException

from shared_python.db import check_db_health, get_conn
from shared_python.security import UserContext, get_current_user

app = FastAPI(title="evaluation", version="1.0.0")

RUBRIC_VERSION = "rubric_v1.0"
EVALUATOR_VERSION = "eval_engine_v1.0"


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "evaluation"}


@app.get("/readyz")
def readyz() -> dict:
    db_ok = check_db_health()
    return {"status": "ready" if db_ok else "degraded", "service": "evaluation", "depends": ["postgres"]}


@app.post("/answers/evaluate", summary="Evaluate a candidate answer with evidence and persist")
async def evaluate_answer(
    question_id: str = Body(...),
    question_type: str = Body(...),
    candidate_answer: str = Body(...),
    question_context: dict = Body(...),
    expected_concepts: list = Body(...),
    candidate_knowledge_map: dict = Body(...),
    interview_session_id: Optional[str] = Body(None),
    candidate_profile_id: Optional[str] = Body(None),
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    technical_correctness = assess_technical_correctness(candidate_answer, expected_concepts)
    conceptual_depth = assess_conceptual_depth(candidate_answer, question_type, question_context)
    logical_reasoning = assess_logical_reasoning(candidate_answer)
    communication_quality = assess_communication_quality(candidate_answer)

    overall_score = round(
        (technical_correctness + conceptual_depth + logical_reasoning + communication_quality) / 4 * 100,
        2,
    )
    strengths = identify_strengths(candidate_answer)
    weaknesses = identify_weaknesses(candidate_answer, expected_concepts)
    missing_concepts = find_missing_concepts(expected_concepts, candidate_answer)
    demonstrated = [c for c in expected_concepts if c.lower() in candidate_answer.lower()]
    confidence = calculate_confidence(candidate_answer, expected_concepts, question_type)
    followup_potential = followup_potential_assessment(overall_score, missing_concepts, conceptual_depth)

    eval_id = None
    with get_conn() as conn:
        prof_id = candidate_profile_id
        if not prof_id:
            prof = conn.execute(
                "SELECT id::text FROM candidate_profiles WHERE user_id = %s::uuid ORDER BY created_at DESC LIMIT 1",
                (current_user.user_id,),
            ).fetchone()
            if prof:
                prof_id = prof["id"]
        if prof_id:
            sess_uuid = None
            if interview_session_id:
                try:
                    uuid.UUID(interview_session_id)
                    sess_uuid = interview_session_id
                except ValueError:
                    sess_uuid = None
            row = conn.execute(
                """
                INSERT INTO evaluations (
                    interview_session_id, candidate_id, question_id, question_type,
                    candidate_answer, question_context, expected_concepts,
                    technical_correctness, conceptual_depth, logical_reasoning,
                    communication_quality, overall_score, strengths, weaknesses,
                    missing_concepts, confidence, followup_potential, evaluated_by
                ) VALUES (
                    %s::uuid, %s::uuid, %s, %s, %s, %s::jsonb, %s::jsonb,
                    %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s, %s, %s::uuid
                )
                RETURNING id::text
                """,
                (
                    sess_uuid,
                    prof_id,
                    question_id,
                    question_type,
                    candidate_answer,
                    json.dumps(question_context),
                    json.dumps(expected_concepts),
                    round(technical_correctness * 100, 2),
                    round(conceptual_depth * 100, 2),
                    round(logical_reasoning * 100, 2),
                    round(communication_quality * 100, 2),
                    overall_score,
                    json.dumps(strengths),
                    json.dumps(weaknesses),
                    json.dumps(missing_concepts),
                    round(confidence * 100, 2),
                    followup_potential,
                    current_user.user_id,
                ),
            ).fetchone()
            eval_id = row["id"]

    return {
        "evaluation_id": eval_id,
        "question_id": question_id,
        "rubric_version": RUBRIC_VERSION,
        "evaluator_version": EVALUATOR_VERSION,
        "provider_mode": "HEURISTIC_RUBRIC",
        "is_production_ai": False,
        "technical_correctness": round(technical_correctness, 2),
        "conceptual_depth": round(conceptual_depth, 2),
        "logical_reasoning": round(logical_reasoning, 2),
        "communication_quality": round(communication_quality, 2),
        "score": overall_score,
        "demonstrated_knowledge": demonstrated,
        "missing_concepts": missing_concepts,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "evidence": extract_evidence(candidate_answer),
        "confidence": round(confidence, 2),
        "followup_potential": followup_potential,
    }


@app.get("/v1/evaluations/session/{session_id}")
def get_session_evaluations(
    session_id: str,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    with get_conn() as conn:
        sess = conn.execute(
            "SELECT user_id::text FROM interview_sessions WHERE id = %s::uuid",
            (session_id,),
        ).fetchone()
        if not sess:
            raise HTTPException(status_code=404, detail="Interview session not found")
        if current_user.role != "admin" and sess["user_id"] != current_user.user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        rows = conn.execute(
            """
            SELECT id::text, question_id, question_type, overall_score,
                   strengths, weaknesses, missing_concepts, confidence, evaluation_date
            FROM evaluations
            WHERE interview_session_id = %s::uuid
            ORDER BY evaluation_date ASC
            """,
            (session_id,),
        ).fetchall()
    items = [dict(r) for r in rows]
    for it in items:
        it["overall_score"] = float(it["overall_score"])
        it["confidence"] = float(it["confidence"])
    avg = round(sum(i["overall_score"] for i in items) / len(items), 2) if items else 0.0
    return {"session_id": session_id, "average_score": avg, "evaluations": items}


def assess_technical_correctness(answer: str, expected: list) -> float:
    if not answer or not expected:
        return 0.5
    found = sum(1 for concept in expected if concept.lower() in answer.lower())
    return min(1.0, found / max(len(expected), 1))


def assess_conceptual_depth(answer: str, question_type: str, context: dict) -> float:
    if not answer:
        return 0.0
    wc = len(answer.split())
    if wc < 20:
        return 0.3
    if wc < 100:
        return 0.6
    if wc < 300:
        return 0.8
    return 0.9


def assess_logical_reasoning(answer: str) -> float:
    if not answer:
        return 0.0
    markers = ["because", "therefore", "consequently", "however", "first", "second", "finally"]
    found = sum(1 for m in markers if m in answer.lower())
    return min(1.0, 0.2 * found)


def assess_communication_quality(answer: str) -> float:
    if not answer:
        return 0.0
    wc = len(answer.split())
    sc = answer.count(".") + answer.count("?") + answer.count("!")
    if sc == 0:
        return 0.4
    avg = wc / max(sc, 1)
    return 0.85 if 8 <= avg <= 28 else 0.6


def identify_strengths(answer: str) -> list:
    strengths = []
    if len(answer.split()) >= 25:
        strengths.append("Provided detailed explanation")
    if any(k in answer.lower() for k in ("because", "therefore", "trade-off", "latency")):
        strengths.append("Demonstrated causal reasoning")
    return strengths or ["Concise response"]


def identify_weaknesses(answer: str, expected: list) -> list:
    missing = find_missing_concepts(expected, answer)
    if missing:
        return [f"Did not cover: {', '.join(missing[:5])}"]
    return []


def find_missing_concepts(expected: list, answer: str) -> list:
    al = answer.lower()
    return [c for c in expected if c.lower() not in al]


def calculate_confidence(answer: str, expected: list, question_type: str) -> float:
    if not answer:
        return 0.1
    return 0.8 if len(answer.split()) >= 20 and expected else 0.55


def followup_potential_assessment(overall_score: float, missing: list, depth: float) -> bool:
    return bool(missing) or overall_score < 80.0 or depth < 0.7


def extract_evidence(answer: str) -> list:
    sentences = [s.strip() for s in answer.split(".") if s.strip()]
    return sentences[:3]
