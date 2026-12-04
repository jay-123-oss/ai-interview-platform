# Technical Debt & Critical Defects

## P0 Blockers (Security, Startup, Data Integrity)
1. **Unauthenticated / Forgeable JWTs (`auth-identity`, `user-profile`):**
   - `auth-identity/src/infrastructure/security.py` computes `hashlib.sha256(signing_input.encode("utf-8"))` without HMAC or `jwt_secret`. Any attacker can forge arbitrary tokens.
   - `user-profile/src/infrastructure/security.py` decodes JWT payload without verifying the signature at all.
2. **Missing Ownership & Authorization Checks:**
   - `user-profile` `GET /v1/profiles/{profile_id}` and `PUT /v1/profiles/{profile_id}` have no authentication or `user_id` ownership enforcement.
   - `skills-intelligence` and `resume-document` have no authentication or ownership checks.
3. **Broken Database Persistence:**
   - `auth-identity/src/infrastructure/database.py` uses an in-memory `_users_db` dict and is missing `from typing import Optional`.
   - `user-profile/src/infrastructure/database.py` returns `None` from `create_profile` and `update_profile` when `psycopg2.connect()` succeeds, and overwrites `_profiles_db["tmp"]` in fallback mode.
   - `db/migrations/` creates tables in `public` schema, whereas `docs/contracts/data-ownership.md` specifies per-service schemas (`auth`, `profile`, etc.).
4. **Docker Compose Networking & Startup Bugs:**
   - `docker-compose.yml` sets `DATABASE_URL` to `@postgres:5433` instead of `@postgres:5432`.
   - `infra/docker-compose.dev.yml` uses `app:app@localhost:5432/app` while `db/apply_migrations.sh` uses `interview_user:interview_pass@localhost:5433/interview_db`.

## P1 Code & Test Defects
1. **Broken Test Suite:**
   - Running `pytest` without `PYTHONPATH=.` fails collection in 15/16 services (`ModuleNotFoundError: No module named 'src'`).
   - `agent-orchestration` fails collection even with `PYTHONPATH=.` (`No module named 'nats'`).
   - `evaluation/tests/unit/test_evaluate.py` fails 2/2 tests with 404 due to `from main import app`.
   - `skills-intelligence/tests/integration/test_skills_assess.py` fails 2/2 integration tests.
2. **Runtime Exceptions in Existing Code:**
   - `user-profile/src/application/candidate_profile_agent.py`: `datetime` not imported.
   - `career-intel/src/main.py`: `infer_career_goals` references `goals` before assignment (`UnboundLocalError`).
   - `resume-document/src/main.py`: imports nonexistent `DOCXResumeParser`; exposes raw local `file_path` parameter (path traversal risk).
3. **Repository Hygiene:**
   - Stray 0-byte files in repo root (`=0.110,...`, `=0.29,...`, `=2.5,...`, `=3.11...`).
   - Backup files `*.bak` in `apps/services/skills-intelligence/src/`.
   - Empty `packages/contracts`, `packages/shared-python`, `packages/shared-ui`, `scripts/`.
