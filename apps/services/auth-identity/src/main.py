"""auth-identity service entrypoint."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI

from shared_python.db import check_db_health
from api.routes import router  # noqa: E402

app = FastAPI(
    title="auth-identity",
    version="1.0.0",
    description="Authentication and authorization service for AI Interview Platform",
)

app.include_router(router)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "auth-identity"}


@app.get("/readyz")
def readyz() -> dict:
    db_ok = check_db_health()
    return {
        "status": "ready" if db_ok else "degraded",
        "service": "auth-identity",
        "depends": {"postgres": db_ok},
    }
