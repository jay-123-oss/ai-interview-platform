"""analytics service: Candidate performance aggregates, timeseries, and platform metrics."""

from __future__ import annotations

import json
from typing import Any

from fastapi import Depends, FastAPI, status
from pydantic import BaseModel, Field

from shared_python.db import check_db_health, get_conn
from shared_python.security import UserContext, get_current_user

app = FastAPI(title="analytics", version="1.0.0")


class SnapshotCreate(BaseModel):
    interviews_completed: int = 0
    avg_score: float = 0.0
    skill_scores: dict[str, float] = Field(default_factory=dict)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "analytics"}


@app.get("/readyz")
def readyz() -> dict:
    db_ok = check_db_health()
    return {"status": "ready" if db_ok else "degraded", "service": "analytics", "depends": {"postgres": db_ok}}


@app.get("/v1/analytics/overview")
def get_overview(current_user: UserContext = Depends(get_current_user)) -> dict:
    with get_conn() as conn:
        sess_row = conn.execute(
            """
            SELECT COUNT(*) AS total_interviews,
                   COUNT(*) FILTER (WHERE status = 'completed') AS completed_interviews
            FROM interview_sessions
            WHERE user_id = %s::uuid
            """,
            (current_user.user_id,),
        ).fetchone()

        eval_row = conn.execute(
            """
            SELECT COALESCE(AVG(e.overall_score), 0) AS avg_score,
                   COUNT(e.id) AS total_evaluations
            FROM evaluations e
            JOIN candidate_profiles cp ON cp.id = e.candidate_id
            WHERE cp.user_id = %s::uuid
            """,
            (current_user.user_id,),
        ).fetchone()

        exec_row = conn.execute(
            """
            SELECT COUNT(*) AS total_agent_runs,
                   COALESCE(SUM(tokens_used), 0) AS total_tokens,
                   COALESCE(SUM(cost_usd), 0) AS total_cost_usd
            FROM agent_executions
            WHERE user_id = %s::uuid
            """,
            (current_user.user_id,),
        ).fetchone()

    return {
        "user_id": current_user.user_id,
        "total_interviews": int(sess_row["total_interviews"]),
        "completed_interviews": int(sess_row["completed_interviews"]),
        "avg_score": round(float(eval_row["avg_score"]), 2),
        "total_evaluations": int(eval_row["total_evaluations"]),
        "total_agent_runs": int(exec_row["total_agent_runs"]),
        "total_tokens": int(exec_row["total_tokens"]),
        "total_cost_usd": round(float(exec_row["total_cost_usd"]), 6),
    }


@app.post("/v1/analytics/snapshot", status_code=status.HTTP_201_CREATED)
def record_snapshot(
    req: SnapshotCreate,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO analytics_snapshots (user_id, interviews_completed, avg_score, skill_scores)
            VALUES (%s::uuid, %s, %s, %s::jsonb)
            RETURNING id::text, user_id::text, metric_date, interviews_completed, avg_score, skill_scores, created_at
            """,
            (
                current_user.user_id,
                req.interviews_completed,
                req.avg_score,
                json.dumps(req.skill_scores),
            ),
        ).fetchone()
    out = dict(row)
    out["avg_score"] = float(out["avg_score"])
    return {"snapshot": out}


@app.get("/v1/analytics/timeseries")
def get_timeseries(
    limit: int = 30,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT metric_date, interviews_completed, avg_score, skill_scores, created_at
            FROM analytics_snapshots
            WHERE user_id = %s::uuid
            ORDER BY metric_date ASC, created_at ASC
            LIMIT %s
            """,
            (current_user.user_id, limit),
        ).fetchall()
    series = []
    for r in rows:
        item = dict(r)
        item["avg_score"] = float(item["avg_score"])
        item["metric_date"] = str(item["metric_date"])
        series.append(item)
    return {"series": series}
