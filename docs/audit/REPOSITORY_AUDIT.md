# Repository Audit

**Date:** 2026-12-03  
**Workspace:** `/home/jaydeep/Desktop/interview`  
**Python Environment:** Python 3.14.4 (`/usr/bin/python3`), `pytest`, `uv`  

## 1. Executive Summary

The repository is an early-stage monorepo scaffold containing 16 service directories under `apps/services/` (15 documented in `docs/ARCHITECTURE.md` + `skills-intelligence` added separately), 6 SQL migration scripts in `db/migrations/`, architecture/ADR/contract docs in `docs/`, and two Docker Compose files (`docker-compose.yml` and `infra/docker-compose.dev.yml`).

**Critical finding:** While historical notes claim Phase 1 services are operational, actual code inspection and test execution show that **no service has real PostgreSQL persistence, real JWT signature verification, or working end-to-end flows**. Several services have critical security bugs, broken imports, or failing tests. `apps/web`, `packages/contracts`, `packages/shared-python`, and `packages/shared-ui` are completely empty.

## 2. Infrastructure & Runtime Verification

### 2.1 Docker & Datastores
- `infra/docker-compose.dev.yml` defines `postgres:16` (5432), `redis:7` (6379), `nats:2.10` (4222/8222 with `-js`), `qdrant/qdrant` (6333). Currently `redis`, `nats`, and `qdrant` are `Up`; `infra-postgres-1` is `Created` (not running).
- Root `docker-compose.yml` defines `postgres:15` (mapped `5433:5432`), `nats:latest`, `redis:7-alpine`, and 9 application containers. All `interview-*` containers are currently `Exited`.
- **Bug in `docker-compose.yml`:** Services set `DATABASE_URL=postgresql://interview_user:interview_pass@postgres:5433/interview_db`. Inside the Docker bridge network, PostgreSQL listens on `5432`, not `5433` (which is only the host-mapped port).

### 2.2 Database Migrations (`db/migrations/`)
6 SQL migrations exist in `db/migrations/` and target the `public` schema (contrary to `docs/contracts/data-ownership.md` which specifies per-service schemas `auth`, `profile`, `resume`, `interview`, `eval`, etc.):
1. `20261203_001_create_users_table.sql` — `users`
2. `20261203_002_create_candidate_profiles_table.sql` — `candidate_profiles`
3. `20261203_003_create_skills_assessments_table.sql` — `skills_assessments`
4. `20261203_004_create_interview_sessions_table.sql` — `interview_sessions`
5. `20261203_005_create_resume_documents_table.sql` — `resume_documents`
6. `20261203_006_create_evaluations_table.sql` — `evaluations`

`db/apply_migrations.sh` targets `localhost:5433` (`interview_db`). Because `interview-postgres-1` is stopped, these tables are not verified against a live DB yet.

### 2.3 Shared Packages & Frontend
- `packages/contracts/`: Empty (0 files).
- `packages/shared-python/`: Empty (0 files).
- `packages/shared-ui/`: Empty (0 files).
- `scripts/`: Empty (0 files).
- `apps/web/`: Does not exist.
- Root directory contains 4 stray 0-byte files from a shell redirection typo (`=0.110,...`, `=0.29,...`, `=2.5,...`, `=3.11...`).

## 3. Microservice-by-Microservice Audit

| Service | Code Status | Test Result (`PYTHONPATH=. python3 -m pytest`) | Critical Findings |
|---|---|---|---|
| `auth-identity` | PARTIAL / CRITICAL BUGS | `1 passed` (`test_health.py` only) | Uses in-memory `_users_db` dict instead of PostgreSQL; `database.py` missing `from typing import Optional`; `security.py` `create_access_token` hashes `signing_input` with plain `sha256` WITHOUT the secret key or HMAC; `register` sets `sub=email` while `get_current_user` looks up by `user_id`. |
| `user-profile` | PARTIAL / CRITICAL BUGS | `1 passed` (`test_health.py` only) | `security.py` `decode_token` decodes base64 payload WITHOUT verifying JWT signature; `database.py` `create_profile`/`update_profile`/`list_profiles` return `None`/`[]` when DB connects and fall back to `_profiles_db["tmp"]`; `get_profile_endpoint` has no auth/ownership check; `candidate_profile_agent.py` uses `datetime.utcnow()` without importing `datetime`. |
| `skills-intelligence` | PARTIAL / FAILING TESTS | `1 passed, 2 failed` | `test_assess_skills_endpoint` fails (`coverage_gaps` missing); `test_consolidate_skills_endpoint` fails (404: route is `/v1/{candidate_id}/consolidate`, test calls `/v1/consolidate`); no DB persistence; no auth; `.bak` files left in `src/`. |
| `resume-document` | PARTIAL | `1 passed` (`test_health.py` only) | `/api/v1/resume/parse` accepts raw `file_path: str` (path traversal risk, no upload endpoint); references missing `DOCXResumeParser`; regex/keyword-only PDF parser; no DB persistence; no auth. |
| `evaluation` | MOCK / FAILING TESTS | `1 passed, 2 failed` | `test_evaluate_answer_valid` and `test_evaluate_answer_missing_fields` fail with 404 (`tests/unit/test_evaluate.py` imports `from main import app` instead of `src.main`); heuristic keyword/word-count scoring only; no LLM, no DB write, no NATS publish. |
| `career-intel` | MOCK | `1 passed` (`test_health.py` only) | Rule-based/hardcoded dicts; `infer_career_goals` references undefined `goals` (`if not goals:` -> `UnboundLocalError`); no DB, no NATS. |
| `agent-orchestration` | MOCK / BROKEN IMPORT | Collection error (`No module named 'nats'`) | In-memory `agent_registry` and `interview_sessions`; `run_interview_orchestration` is a placeholder loop with hardcoded sample questions and no real agent calls or LangGraph runtime. |
| `api-gateway` | STUB | `1 passed` (`test_health.py`) | 9-line `/healthz` stub only. No routing, auth, rate limiting, or proxy. |
| `company-job` | STUB | `1 passed` (`test_health.py`) | 9-line `/healthz` stub only. |
| `research` | STUB | `1 passed` (`test_health.py`) | 9-line `/healthz` stub only. |
| `knowledge-rag` | STUB | `1 passed` (`test_health.py`) | 9-line `/healthz` stub only. |
| `interview-mgmt` | STUB | `1 passed` (`test_health.py`) | 9-line `/healthz` stub only. |
| `realtime-interview` | STUB | `1 passed` (`test_health.py`) | 9-line `/healthz` stub only. |
| `analytics` | STUB | `1 passed` (`test_health.py`) | 9-line `/healthz` stub only. |
| `notification` | STUB | `1 passed` (`test_health.py`) | 9-line `/healthz` stub only. |
| `file-media` | STUB | `1 passed` (`test_health.py`) | 9-line `/healthz` stub only. |
