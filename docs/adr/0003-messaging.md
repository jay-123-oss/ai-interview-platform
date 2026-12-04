# ADR-0003: NATS + JetStream + gRPC messaging

**Status:** Accepted

## Context
Need fast agent/service comms, durable events, typed sync calls, and live streaming.

## Decision
- **NATS Core** req/reply for synchronous agent↔agent.
- **JetStream** for durable async events (at-least-once).
- **gRPC + Protobuf** for typed service↔service sync.
- **REST + WebSocket** for frontend↔backend + live interview streaming.
- **LangGraph + Temporal** for long-running workflows.

## Rules
- Every message: `event_id`, `correlation_id`, `schema_version`, `retry_policy`.
- Consumers idempotent (dedupe by `event_id`); DLQ for poison messages.
- Timeouts + circuit breakers + message versioning + transactional outbox where needed.
- Agents mediated by Master Orchestrator + bus; no agent mesh.