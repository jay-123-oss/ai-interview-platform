# Open-Source Reuse Decisions

1. **Primary Agent Orchestration:** Use `langgraph` (MIT) via official Python SDK. Reject Microsoft Agent Framework to avoid dual orchestration runtimes (ADR-0004, ADR-0007).
2. **Tooling, Sandboxing & Delegation Patterns:** Adopt Hermes Agent's (`NousResearch/hermes-agent`, MIT) architectural patterns (tool registry, permission scopes, bounded delegation, subagent isolation) as clean internal Python modules rather than vendoring the CLI/agent loop.
3. **Vector Retrieval:** Use `qdrant` + `qdrant-client` (Apache-2.0) for dense + sparse hybrid retrieval and strict payload-based tenant/candidate isolation.
4. **Messaging:** Use `nats-server` + `nats-py` (Apache-2.0) for NATS Core req/reply and JetStream durable events.
5. **RAG Evaluation:** Use `ragas` (Apache-2.0) for faithfulness, context relevance, and answer relevance evaluation suites.
6. **Observability:** Use `langfuse` (MIT) and `opentelemetry-api`/`opentelemetry-sdk` (Apache-2.0) behind an optional adapter with PII redaction.
7. **Browser Research:** Use `browser-use` (MIT) only inside `research` service with SSRF, robots.txt, rate-limit, and prompt-injection defenses.
8. **Document Parsing:** Use `pdfplumber` (MIT) and `python-docx` (MIT) for lightweight CPU-friendly parsing.
