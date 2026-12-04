# ADR-0004: LangGraph primary, Temporal for durable workflows

**Status:** Accepted

## Context
Two candidate orchestration engines. Overlap risk.

## Decision
- **LangGraph** = primary agent orchestration (stateful graphs, branching, agent
  runtime inside agent-orchestration service).
- **Temporal** = durable distributed business workflows (long-running research,
  interview lifecycle recovery, retries).
- Avoid duplicating the same workflow logic in both. LangGraph nodes call Temporal
  activities when durability across service restarts is required.

## Consequences
- Clear boundary: in-process agent reasoning (LangGraph) vs durable orchestration
  (Temporal).
- Temporal introduced only in phases that need durability (not Phase 1).