# Interview Engine Architecture

## State Machine & Adaptive Loop
- **LangGraph Orchestrator (`apps/services/agent-orchestration/src/graph.py`)**:
  - `analyze_answer` -> `calibrate_difficulty` -> `decide_next_action` -> `generate_question`.
  - Checkpointed via `MemorySaver` keyed by `(user_id, session_id)`.
  - Difficulty levels: `foundation` -> `beginner` -> `intermediate` -> `advanced` -> `expert`.
- **Persistent Session Lifecycle (`apps/services/interview-mgmt/src/main.py`)**:
  - `POST /v1/interviews`: Creates `interview_sessions` row + initial `interview_turns` record.
  - `POST /v1/interviews/{id}/answer`: Enforces ownership, records candidate turn, adapts difficulty, generates contextual follow-up via `LLMGateway`, persists interviewer turn.
  - `POST /v1/interviews/{id}/pause`, `/resume`, `/end`, `GET /v1/interviews/{id}`.
- **Realtime Streaming (`apps/services/realtime-interview/src/main.py`)**:
  - `WS /ws/interview/{session_id}`: Handles `transcript_partial`, `interrupt`, and `transcript_final` with latency measurement.
