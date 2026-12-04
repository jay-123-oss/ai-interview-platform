"""skills-intelligence service — Skills Intelligence Agent core logic.

Assesses skills at three levels:
- claimed: what the candidate states on their resume/application
- demonstrated: what the candidate has shown in interviews, exercises, or tests
- verified: what has been confirmed through references, work products, or validated assessments
"""
from fastapi import FastAPI

app = FastAPI(title="skills-intelligence", version="0.1.0")

from .api.routes import router  # noqa: E402
app.include_router(router)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "skills-intelligence"}


@app.get("/readyz")
def readyz() -> dict:
    return {
        "status": "ready",
        "service": "skills-intelligence",
        "depends": ["postgres"],
    }