"""Stateful LangGraph adaptive interview engine with memory, claims, and anti-repetition."""

from __future__ import annotations

from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from .checkpoint import PostgresCheckpointSaver

DIFFICULTY_ORDER = ["foundation", "beginner", "intermediate", "advanced", "expert"]


class InterviewTurnState(TypedDict, total=False):
    session_id: str
    job_role: str
    target_company: str
    interview_type: str
    personality: str
    difficulty: str
    stage: Literal["intro", "technical_core", "project_deep_dive", "system_design", "closing"]
    turn_index: int
    last_question: str
    candidate_answer: str
    asked_questions: list[str]
    previous_answers: list[str]
    technical_claims: list[str]
    knowledge_gaps: list[str]
    topics_covered: list[str]
    remaining_topics: list[str]
    answer_quality: float
    missing_details: list[str]
    next_action: Literal["follow_up", "clarify", "deep_dive", "next_topic", "step_down", "close"]
    next_question: str


def analyze_answer_node(state: InterviewTurnState) -> dict[str, Any]:
    ans = state.get("candidate_answer", "").strip()
    words = len(ans.split())
    lower = ans.lower()

    uncertainty_markers = ("don't know", "not sure", "no idea", "unsure", "forgot")
    is_uncertain = any(m in lower for m in uncertainty_markers)

    # Extract technical claims mentioned in answer
    known_concepts = [
        "postgresql", "redis", "kafka", "nats", "docker", "kubernetes",
        "mvcc", "cache", "sharding", "partition", "index", "circuit breaker",
        "idempotency", "oauth", "jwt", "latency", "throughput", "async",
    ]
    claims = list(state.get("technical_claims", []))
    for c in known_concepts:
        if c in lower and c not in claims:
            claims.append(c)

    gaps = list(state.get("knowledge_gaps", []))
    if is_uncertain or words < 8:
        quality = 0.25
        missing = ["concrete_explanation", "example"]
        if state.get("topics_covered"):
            gaps.append(state["topics_covered"][-1])
    elif words < 25:
        quality = 0.55
        missing = ["trade_offs", "edge_cases"]
    else:
        quality = 0.85
        missing = []

    prev_answers = list(state.get("previous_answers", []))
    if ans:
        prev_answers.append(ans[:400])

    return {
        "answer_quality": quality,
        "missing_details": missing,
        "technical_claims": claims[-20:],
        "knowledge_gaps": gaps[-10:],
        "previous_answers": prev_answers[-10:],
    }


def calibrate_difficulty_node(state: InterviewTurnState) -> dict[str, Any]:
    cur = state.get("difficulty", "intermediate")
    idx = DIFFICULTY_ORDER.index(cur) if cur in DIFFICULTY_ORDER else 2
    q = state.get("answer_quality", 0.5)
    if q >= 0.8 and idx < len(DIFFICULTY_ORDER) - 1:
        new_diff = DIFFICULTY_ORDER[idx + 1]
    elif q <= 0.3 and idx > 0:
        new_diff = DIFFICULTY_ORDER[idx - 1]
    else:
        new_diff = cur
    return {"difficulty": new_diff}


def decide_next_action_node(state: InterviewTurnState) -> dict[str, Any]:
    turn = state.get("turn_index", 0)
    q = state.get("answer_quality", 0.5)
    ans = state.get("candidate_answer", "").lower()
    if turn >= 12:
        action: Literal["follow_up", "clarify", "deep_dive", "next_topic", "step_down", "close"] = "close"
    elif "?" in ans and len(ans.split()) < 15:
        action = "clarify"
    elif q <= 0.3:
        action = "step_down"
    elif state.get("missing_details"):
        action = "follow_up"
    elif q >= 0.8:
        action = "deep_dive"
    else:
        action = "next_topic"
    return {"next_action": action}


def generate_question_node(state: InterviewTurnState) -> dict[str, Any]:
    action = state["next_action"]
    diff = state.get("difficulty", "intermediate")
    role = state.get("job_role", "Software Engineer")
    asked = list(state.get("asked_questions", []))
    claims = state.get("technical_claims", [])
    remaining = list(state.get("remaining_topics", []))
    covered = list(state.get("topics_covered", []))
    ans_snippet = state.get("candidate_answer", "")[:70]
    anchor = claims[-1] if claims else (ans_snippet or "your approach")

    if action == "close":
        q_text = "Thank you for walking through these engineering topics today. Do you have any questions for me about the role?"
    elif action == "clarify":
        q_text = f"Of course — to clarify, we are focusing on {anchor} in the context of {role}. How would you structure the core components?"
    elif action == "step_down":
        q_text = f"No problem at all — let's step back to fundamentals for {role}. Can you walk through a simple example of how you've used {anchor}?"
    elif action == "follow_up":
        missing = ", ".join(state.get("missing_details", ["trade-offs"]))
        q_text = f"Building on your point about {anchor}, could you elaborate on {missing} and failure handling?"
    elif action == "deep_dive":
        q_text = f"At the {diff} level regarding {anchor}: what architectural trade-offs, security risks, or tail-latency bottlenecks would you watch for?"
    else:
        next_topic = remaining.pop(0) if remaining else "distributed reliability"
        if next_topic not in covered:
            covered.append(next_topic)
        q_text = f"Let's transition to {next_topic} at the {diff} level for {role}: how would you design and test this in production?"

    # Anti-repetition guard
    if q_text in asked:
        q_text = f"[Turn {state.get('turn_index', 0) + 1}] Following up on {anchor}: what concrete metrics or tests would validate your design?"
    asked.append(q_text)

    return {
        "next_question": q_text,
        "asked_questions": asked[-20:],
        "topics_covered": covered,
        "remaining_topics": remaining,
    }


def build_interview_graph():
    builder = StateGraph(InterviewTurnState)
    builder.add_node("analyze_answer", analyze_answer_node)
    builder.add_node("calibrate_difficulty", calibrate_difficulty_node)
    builder.add_node("decide_next_action", decide_next_action_node)
    builder.add_node("generate_question", generate_question_node)

    builder.add_edge(START, "analyze_answer")
    builder.add_edge("analyze_answer", "calibrate_difficulty")
    builder.add_edge("calibrate_difficulty", "decide_next_action")
    builder.add_edge("decide_next_action", "generate_question")
    builder.add_edge("generate_question", END)

    return builder.compile(checkpointer=PostgresCheckpointSaver())


interview_graph = build_interview_graph()
