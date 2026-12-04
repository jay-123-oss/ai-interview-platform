# Agent Platform Architecture

## Runtime Components (`packages/shared-python/shared_python/`)
- **AgentRegistry & AgentMetadata**: Declares each agent's ID, version, host service, allowed tools, permission scopes, memory scopes, model tier, token/cost budget, timeout, retry policy, and max delegation depth.
- **ToolRegistry & ToolPermissionManager**: Enforces per-agent tool allowlists, scope checks, and `asyncio.wait_for` timeouts.
- **AgentExecutor**: Executes agents with retry/backoff, delegation depth enforcement (`max_delegation_depth`), schema validation, OpenTelemetry/Langfuse spans, and PostgreSQL `agent_executions` audit logging.
- **Guardrails**: Scans untrusted inputs/documents for prompt injection patterns, wraps external content in `<UNTRUSTED_DOCUMENT>` delimiters, and redacts PII/secrets in telemetry.
- **AgentMemoryManager**: PostgreSQL-backed scoped memory (`memory_records`) strictly isolated by `(scope, user_id, interview_id)` with optional TTL expiry.
- **LLMGateway**: Provider-independent model registry, tier-based routing (`fast`, `balanced`, `reasoning`), circuit breakers, token/cost budget tracking, and deterministic local fallback when no `LLM_API_KEY` is configured.
