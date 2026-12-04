# Requirements (condensed)

Source: Master PRD v1.0 + Master Build Prompt. Full detail remains in the PRD;
this is the working checklist for implementation.

## 1. Product goals
- Autonomous AI interviews (no human interviewer).
- Personalized, adaptive, research-driven.
- Evidence-based evaluation (no unsupported hiring claims).
- Continuous improvement tracking + career coaching.

## 2. Users & levels
- Students, freshers, professionals, career switchers.
- Levels: Beginner → Expert.

## 3. Auth & onboarding
- Register/login, email verify, password recovery, sessions, logout, account deletion.
- Onboarding: personal, education, resume+experience, skills, projects, career goals,
  language proficiency, professional links, interview prefs, knowledge self-assessment.

## 4. Candidate intelligence
- Parse resume → structured profile.
- Distinguish Claimed / Demonstrated / Verified skill + confidence.
- Per-skill knowledge map with evidence + history.

## 5. Agents
- 20 logical agents (see ARCHITECTURE §5) + Master Orchestrator.
- Each: typed I/O schema, tools, permissions, memory policy, limits, errors, logs,
  eval criteria.

## 6. Research & agentic RAG
- Public web/company/job/technical/interview-pattern research with traceable sources.
- Hybrid retrieval: semantic + keyword + metadata filter + rerank + KG + citations.
- Pipeline: discover→ingest→extract→clean→classify→chunk→metadata→embed→index→
  KG→retrieve→rerank→context→cite.
- Browser safety: no auth bypass, no CAPTCHA bypass, respect robots/ToS/rate limits,
  treat page content as untrusted, audit logs.

## 7. Memory
- Candidate / Interview / Knowledge layers, isolated per user+interview, recoverable.

## 8. Interview engine
- Types: Technical, HR, Behavioral, Coding, DSA, System Design, Project Deep Dive,
  Resume-Based, Company-Specific, Mock, Communication.
- Difficulty: Beginner/Intermediate/Advanced/Expert.
- Prep → pre-generated questions → adaptive loop (ask→analyze→follow-up→adjust→
  update memory→coverage/time control). Avoid repetition.

## 9. Interaction
- Text + voice; optional video avatar (future). STT/TTS, history, consent recording,
  interruption handling, session recovery.

## 10. Evaluation
- Correctness, depth, reasoning, problem-solving, practical, communication,
  project, system design, time mgmt.
- Per-question/topic/skill/overall scores + confidence + evidence.
- Report: strengths, gaps, wrong concepts, suggestions, next interview.
- Validate scoring vs benchmark questions.

## 11. Dashboard
- Overview, interview mgmt, analytics, improvement tracker, career intel, settings.

## 12. NFRs
- Performance, scalability, security, reliability, privacy (consent, export, delete).
- AI quality framework: relevance, correctness, citation validity, scoring
  consistency, memory accuracy, latency, tokens, cost/interview.

## 13. Acceptance (first prod release)
1 register+onboard, 2 resume mgmt, 3 knowledge profile, 4 research w/ sources,
5 generate questions, 6 autonomous interview, 7 contextual follow-ups, 8 evaluate,
9 report, 10 history, 11 improvement tracking, 12 isolation/security, 13 failed
agents don't corrupt state, 14 reproducible/auditable results.

## 14. Stack (provisional, validate via PoC)
Next.js/TS, Tailwind+shadcn, Python/FastAPI, LangGraph, Temporal, NATS+JetStream,
gRPC, PostgreSQL, Qdrant, Redis, R2/S3, Unstructured, Keycloak, OTel+Langfuse,
Docker. Model-provider abstraction (no hardcoded LLM).