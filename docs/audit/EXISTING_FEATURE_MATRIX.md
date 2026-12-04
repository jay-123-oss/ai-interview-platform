# Existing Feature Matrix

Classification criteria:
- `PASS` = Implemented and execution-tested.
- `PARTIAL` = Partially implemented.
- `FAIL` = Implemented but broken.
- `MOCK` = Fake or simulated implementation.
- `NOT IMPLEMENTED` = Missing.
- `NOT TESTED` = No execution evidence.

| Domain / Feature | Service | Status | Evidence / Notes |
|---|---|---|---|
| Health checks (`/healthz`) across 15/16 services | All except `agent-orchestration` | PASS | `test_health.py` passes with `PYTHONPATH=. python3 -m pytest`. |
| `agent-orchestration` `/healthz` | `agent-orchestration` | FAIL | `ModuleNotFoundError: No module named 'nats'` during pytest collection. |
| User Registration & Login | `auth-identity` | FAIL | In-memory `_users_db` only; `database.py` missing `Optional` import; `register` sets `sub=email` while `get_current_user` looks up `user_id`; no DB persistence. |
| JWT Token Signing & Verification | `auth-identity`, `user-profile` | FAIL | `auth-identity` signs with unkeyed `sha256` (no HMAC secret); `user-profile` decodes base64 without verifying signature at all. |
| Password Reset & Email Verification | `auth-identity` | NOT TESTED / PARTIAL | Routes exist in `routes.py` backed by in-memory dict; no email delivery or DB persistence. |
| Candidate Profile CRUD | `user-profile` | FAIL | `database.py` returns `None`/`[]` when Postgres connects; falls back to `_profiles_db["tmp"]`; missing ownership checks on `GET`/`PUT`. |
| Candidate Intelligence Agents (Profile, Edu, Skills, Project) | `user-profile` | PARTIAL | Heuristic/stub endpoints in `src/application/`; `candidate_profile_agent.py` has `NameError` (`datetime` not imported); no DB/NATS. |
| Skills Assessment & Consolidation | `skills-intelligence` | FAIL | `tests/integration/test_skills_assess.py` has 2 failing tests (`coverage_gaps` missing, `/v1/consolidate` 404); no DB persistence. |
| Resume PDF Parsing | `resume-document` | PARTIAL | `PDFResumeParser` uses `pdfplumber` + keyword matching; takes local `file_path` instead of upload; no DB write. |
| Resume DOCX Parsing | `resume-document` | FAIL | Calls `from .infrastructure.docx_parser import DOCXResumeParser`, which does not exist. |
| Answer Evaluation | `evaluation` | FAIL / MOCK | Heuristic keyword/word-count scoring; `test_evaluate.py` fails with 404 (`from main import app`). |
| Career Coaching & Roadmaps | `career-intel` | MOCK | Rule-based templates; `infer_career_goals` has `UnboundLocalError`; no DB/NATS. |
| Agent Runtime & Orchestration | `agent-orchestration` | MOCK | In-memory dicts, hardcoded sample questions, no LangGraph, no tool registry, no budgets/guardrails. |
| API Gateway (routing, auth edge, rate limit) | `api-gateway` | NOT IMPLEMENTED | `/healthz` stub only. |
| Company & Job Intelligence | `company-job` | NOT IMPLEMENTED | `/healthz` stub only. |
| Autonomous Research Engine | `research` | NOT IMPLEMENTED | `/healthz` stub only. |
| Knowledge & Agentic RAG (Qdrant, hybrid search) | `knowledge-rag` | NOT IMPLEMENTED | `/healthz` stub only. |
| Interview Management & State Machine | `interview-mgmt` | NOT IMPLEMENTED | `/healthz` stub only. |
| Realtime Voice / WebSocket / WebRTC | `realtime-interview` | NOT IMPLEMENTED | `/healthz` stub only. |
| Analytics & Reporting | `analytics` | NOT IMPLEMENTED | `/healthz` stub only. |
| Notifications | `notification` | NOT IMPLEMENTED | `/healthz` stub only. |
| File & Media Storage (S3/R2) | `file-media` | NOT IMPLEMENTED | `/healthz` stub only. |
| Shared Contracts & Python Utils | `packages/*` | NOT IMPLEMENTED | Directories are empty. |
| Frontend Web App (`apps/web`) | `apps/web` | NOT IMPLEMENTED | Directory does not exist. |
| Database Schema & Migrations | `db/migrations/` | NOT TESTED | 6 SQL files exist for `public` schema; not yet applied/verified against running Postgres. |
