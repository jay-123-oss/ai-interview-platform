# ADR-0006: Memory isolated by user + interview

**Status:** Accepted

## Context
Candidate/Interview/Knowledge memory must not leak across users or sessions.

## Decision
Every memory record keyed by `(user_id, interview_id?, scope)`. Knowledge memory
shared read-only across users but write-controlled by research service. Interview
memory ephemeral + persisted for recovery with TTL.

## Consequences
- Strong privacy/isolation.
- Requires careful key design + access checks in every memory adapter.