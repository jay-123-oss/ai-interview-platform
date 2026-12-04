# Service Verification Matrix

| Service | Status | Verified Capabilities | Identified Gaps / Severity |
|---|---|---|---|
| `auth-identity` | PARTIAL | Register, login, bcrypt, PyJWT HS256, refresh rotation, `/auth/me`, account delete (`2 passed`). | **Medium:** No per-account brute-force lockout on `/auth/login`. |
| `user-profile` | PARTIAL | PostgreSQL CRUD, JWT auth, cross-user 403 isolation (`3 passed`). | **Low:** `src/application/*_agent.py` are heuristic stubs. |
| `resume-document` | PARTIAL | Multipart upload, SHA-256, PDF/DOCX/TXT/MD parse, DB write, 403 isolation (`3 passed`). | **Medium:** Missing candidate review/correction endpoint & version history. |
| `skills-intelligence` | PARTIAL | Claimed/demonstrated/verified consolidation, `coverage_gaps`, DB write (`4 passed`). | **Medium:** Missing JWT auth on `/v1/assess-skills` & `/v1/consolidate`. |
| `knowledge-rag` | PARTIAL | Qdrant indexing, `candidate_private` isolation, hybrid scoring (`3 passed`). | **High:** Missing doc+vector deletion, explicit `degraded` embedding mode, and Recall@K/MRR evals. |
| `research` | PARTIAL | SSRF IP blocking, `research_jobs` DB write (`3 passed`). | **Medium:** No real public HTML fetch with `robots.txt` & redirect validation. |
| `agent-orchestration` | PARTIAL | LangGraph `StateGraph`, `AgentRegistry` (`3 passed`). | **High:** Uses `MemorySaver` instead of PostgreSQL durable checkpointer. |
| `interview-mgmt` | PARTIAL | Session CRUD, turns, pause/resume/end, 403 isolation (`3 passed`). | **Medium:** No coding/system-design submission endpoint or session recovery state. |
| `realtime-interview` | PARTIAL | WebSocket `transcript_partial`, `interrupt`, `transcript_final` (`3 passed`). | **High:** No JWT auth/ownership on WebSocket; no ASR/TTS provider adapters (`BLOCKED` on keys). |
| `evaluation` | MOCK / PARTIAL | Rubric endpoint `/answers/evaluate` (`4 passed`). | **High:** No DB persistence to `evaluations`, no auth, no rubric versioning/fairness checks. |
| `career-intel` | MOCK / PARTIAL | `/career/coach` template logic (`2 passed`). | **High:** No DB persistence to `career_roadmaps`, no auth/ownership. |
| `api-gateway` | VERIFIED | Proxy, CORS, Redis rate limiter, JWT edge, correlation IDs (`5 passed`). | **Low:** Add max request body size guard. |
| `company-job` | VERIFIED | PostgreSQL `companies` & `job_roles` CRUD (`3 passed`). | **Low:** Add duplicate role check. |
| `file-media` | VERIFIED | Bucket upload, SHA-256, ownership download & delete (`3 passed`). | **Low:** Malware scanner hook stubbed. |
| `analytics` | VERIFIED | Real SQL aggregates & timeseries (`3 passed`). | **Low:** None. |
| `notification` | VERIFIED | Outbox DB + NATS publish + read receipts (`3 passed`). | **Low:** Retry worker for failed dispatches. |
