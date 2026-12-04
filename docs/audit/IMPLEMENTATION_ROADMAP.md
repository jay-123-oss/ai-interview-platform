# Implementation Roadmap

Phased, dependency-aware execution plan. Each phase requires vertical-slice implementation, automated tests, regression checks, and documentation updates.

## Phase 0: Audit & Architecture Baseline (Current)
- Complete repository audit, feature matrix, OSS reuse audit, technical debt log.
- Clean up stray root files and `.bak` artifacts.

## Phase 1: P0 Foundation (Database, Auth, Ownership, Core Profiles)
- Fix PostgreSQL setup (`infra/docker-compose.dev.yml` + `docker-compose.yml` port `5432` fix) and apply/verify migrations.
- Create `packages/shared-python` with standard JWT (HMAC-SHA256 via `hmac`/`PyJWT`), DB connection pooling, structured logging with correlation IDs, NATS event envelope, and error schemas.
- Fix `auth-identity`: real PostgreSQL persistence, secure bcrypt + HMAC-SHA256 JWTs, refresh token rotation, email verification/reset tokens, real integration tests.
- Fix `user-profile`: real PostgreSQL CRUD, JWT auth + strict `user_id` ownership enforcement, fix `candidate_profile_agent.py`.
- Fix `resume-document`: multipart file upload (PDF/DOCX/TXT/MD), content hashing, DB persistence, ownership checks, safe parsing.
- Fix `skills-intelligence`: fix failing integration tests, DB persistence, claimed/demonstrated/verified consolidation.

## Phase 2: Agent Platform Runtime, LLM Gateway & Observability
- Build Agent Runtime in `packages/shared-python` / `agent-orchestration`: Agent Registry, Lifecycle Manager, Executor, Tool Registry & Permission Manager, Delegation Depth/Budget/Timeout/Retry Controllers, Output Validator, Guardrails.
- Build provider-independent LLM Gateway (Model Registry, Routing, Fallback, Token/Cost Accounting, Structured Output).
- Add Langfuse/OpenTelemetry tracing adapter with PII redaction.

## Phase 3: Advanced Agentic RAG & Research Intelligence
- Implement `knowledge-rag`: multi-format ingestion, semantic/structure/code-aware chunking, embedding abstraction, Qdrant hybrid retrieval (dense + sparse/BM25), reranking, evidence verification, strict tenant/candidate isolation.
- Implement `research`: pre-interview company/role/tech research with source provenance, trust levels, robots/SSRF/prompt-injection defenses.

## Phase 4: Candidate Intelligence & Interview Preparation
- Wire Candidate, Resume, Education, Skills, Project Intelligence agents + Interview Strategy & Question Architect agents.

## Phase 5: Adaptive Interview Conversation Engine
- Implement `interview-mgmt` & `agent-orchestration` LangGraph state machine: conversational turn loop, dynamic follow-ups, adaptive difficulty, project deep-dive, pause/resume, coding/system-design support.

## Phase 6: Real-time Voice, Streaming & Recovery
- Implement `realtime-interview`: WebSocket streaming, VAD/ASR/TTS adapters, interruption handling, latency instrumentation, session recovery.

## Phase 7: Evaluation, Calibration & Career Intelligence
- Fix `evaluation` & `career-intel`: rubric-based evidence scoring, coding/DSA/system-design/behavioral evaluators, fairness/calibration datasets, career roadmaps, DB persistence.

## Phase 8: API Gateway, Frontend & Admin Experience
- Implement `api-gateway` routing/auth/rate-limiting, `analytics`, `notification`, `file-media`.
- Build `apps/web` (Next.js) candidate & admin experience.

## Phase 9: Security, Load Testing & Production Acceptance
- Prompt injection, multi-tenant isolation, authorization, E2E candidate journey, load/concurrency tests, Docker Compose profiles (`core`, `agents`, `rag`, `voice`, `observability`, `full`).
