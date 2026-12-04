# Production Readiness Scorecard

| Gate | Description | Current Status | Notes |
|---|---|---|---|
| **GATE A** | Software Foundation (Auth, DB, Ownership, Contracts) | **PARTIAL** | Core auth/profile/resume verified; `evaluation`, `career-intel`, `realtime-interview` auth gaps remain. |
| **GATE B** | Agent Platform (Runtime, Durable Checkpoints, Budgets) | **PARTIAL** | Runtime/guardrails/budgets work; `agent-orchestration` uses `MemorySaver` instead of Postgres checkpointer. |
| **GATE C** | Agentic RAG (Hybrid, Isolation, Deletion, Eval) | **PARTIAL** | Isolation & Qdrant work; missing doc/vector deletion, explicit degraded mode, and Recall@K/MRR evals. |
| **GATE D** | Interview Intelligence (Adaptive, Deep-Dive, Recovery) | **PARTIAL** | Adaptive loop & pause/resume work; missing coding/system-design & durable checkpointing. |
| **GATE E** | Voice (ASR/TTS Adapters, Streaming, Auth) | **BLOCKED / PARTIAL** | WebSocket streaming & interrupt work; needs WS auth + ASR/TTS adapters (credentials unavailable). |
| **GATE F** | Evaluation (Rubrics, Evidence, DB Persistence, Fairness) | **PARTIAL** | Heuristic scoring only; needs DB persistence, auth, rubric versioning, and fairness checks. |
| **GATE G** | Frontend (Candidate Journey, Admin, E2E) | **PARTIAL** | Core pages build cleanly; missing evaluation report, roadmap view, and Playwright E2E tests. |
| **GATE H** | Production Readiness (Security Suite, Profiles, Runbooks) | **PARTIAL** | Needs Compose profiles, security regression suite, benchmarks, and ops runbooks. |
