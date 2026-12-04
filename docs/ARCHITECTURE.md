# Architecture

## 1. Principles (normative)

1. **20 logical agents, not 20 services.** Agents are modules executed by workers
   inside services. Workers scale independently by load.
2. **Database ownership.** Each service owns its schema. Shared DB *server* is OK;
   cross-service table access is prohibited. Access only via API/events.
3. **Reliable messaging.** Every NATS message carries `event_id`, `correlation_id`,
   `schema_version`, `retry_policy`. JetStream is at-least-once → consumers MUST be
   idempotent (dedupe on `event_id`).
4. **Resource efficiency.** Not every service/agent needs its own process. Use a
   lightweight local profile; add containers only when justified.
5. **Incremental deployment.** Local Docker Compose first. Kubernetes only when
   scaling/discovery needs justify it.

## 2. Communication model

| Path | Technology | Use |
|---|---|---|
| Agent ↔ Agent | NATS Core (req/reply) | Fast synchronous |
| Agent → Agent (events) | NATS JetStream | Durable async |
| Service ↔ Service | gRPC + Protobuf | Typed low-overhead sync |
| Frontend ↔ Backend | REST + WebSocket | APIs + live streaming |
| Long-running workflows | LangGraph + Temporal | Interview/research state, recovery |

**Rule:** agents never mesh-connect. All agent communication is mediated by the
**Master Orchestrator** + the event bus.

## 3. Services (independently deployable)

| # | Service | Owns data |
|---|---|---|
| 1 | api-gateway | (none; routing/auth edge) |
| 2 | auth-identity | users, credentials, sessions, OIDC |
| 3 | user-profile | candidate profiles, education, experience, links, prefs |
| 4 | resume-document | resumes, parsed docs, extracted entities |
| 5 | company-job | companies, job roles, industry data |
| 6 | research | research jobs, raw sources, crawl state |
| 7 | knowledge-rag | chunks, embeddings (Qdrant), KG (optional Neo4j) |
| 8 | agent-orchestration | agent registry, executions, master orchestrator |
| 9 | interview-mgmt | interviews, questions, answers, follow-ups |
| 10 | realtime-interview | live sessions, voice (WebRTC), STT/TTS streams |
| 11 | evaluation | scores, evidence, rubrics |
| 12 | career-intel | roadmaps, recommendations, coach output |
| 13 | analytics | performance aggregates, timeseries |
| 14 | notification | notifications, email/push outbox |
| 15 | file-media | object storage metadata (Cloudflare R2 / S3) |

Each service uses the standard layout in `docs/contracts/service-template.md`.

## 4. Data stores

- **PostgreSQL** — system of record (per-service schemas, one server).
- **Qdrant** — vector search (knowledge-rag owns).
- **Redis** — cache, rate limits, ephemeral session state.
- **Object storage (R2/S3)** — files/media (file-media owns metadata).
- **Neo4j (optional)** — knowledge graph.

## 5. Agent groups (logical)

- **Candidate Intelligence:** Profile, Resume, Education, Skills, Project.
- **Research & Knowledge:** Company, Job Role, Industry, Technical Knowledge,
  Interview Pattern.
- **Interview Prep:** Strategy, Question Architect, Adaptive Question, Difficulty
  Calibration.
- **Interview Execution:** Orchestrator, AI Interviewer, Conversation Intelligence.
- **Evaluation:** Answer Evaluation, Performance Intelligence.
- **Career:** AI Career Coach.

Full registry: `docs/agents/registry.md`.

## 6. Memory layers (isolated by user + interview)

- **Candidate Memory** — profile, claimed/demonstrated/verified skills, history.
- **Interview Memory** — live session state, Q/A, coverage, difficulty.
- **Knowledge Memory** — research, sources, topic graph.

## 7. Security & reliability (summary)

Zero-trust internal comms, OIDC/JWT, RBAC + OPA for tool permissions, encryption
in transit/at rest, secret manager, tenant/user isolation, rate limiting, prompt-
injection defenses for browser agents, audit logs, backups/DR. Full spec: TBD in
`docs/security.md` (Phase 10).

## 8. Local dev profile (16 GB RAM)

Run datastores (postgres, redis, nats, qdrant) via Compose. Run only the services
under active development as local processes. External LLM inference via provider
abstraction. Add Temporal/Keycloak/Neo4j only when their phase needs them.