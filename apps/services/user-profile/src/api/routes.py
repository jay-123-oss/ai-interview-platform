from fastapi import APIRouter, FastAPI, UploadFile, File, HTTPException

# Module-level router that main.py expects to import
router = APIRouter(prefix="/v1", tags=["user-profile"])

from application.candidate_profile_agent import router as profile_router
from application.resume_intelligence_agent import router as resume_router
from application.education_intelligence_agent import router as education_router
from application.skills_intelligence_agent import router as skills_router
from application.project_intelligence_agent import router as projects_router

app = FastAPI(title="user-profile", version="0.1.0")

# Include all routers
app.include_router(router)
app.include_router(profile_router)
app.include_router(resume_router)
app.include_router(education_router)
app.include_router(skills_router)
app.include_router(projects_router)

@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": "user-profile"}

@app.get("/readyz")
def readyz():
    return {"status": "ready", "service": "user-profile", "depends": ["postgres", "nats"]}
