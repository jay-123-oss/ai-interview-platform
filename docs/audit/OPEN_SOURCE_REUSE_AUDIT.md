# Open-Source Reuse Audit

Evaluation of priority open-source projects for selective reuse via clean adapters (per ADR-0007 and Part 2 of Master Build Directive).

| Project | Repository / Source | License | Decision | Reuse Pattern |
|---|---|---|---|---|
| **LangGraph** | `langchain-ai/langgraph` | MIT | **ADOPT (SDK)** | Primary stateful agent orchestration runtime (`StateGraph`, conditional routing, checkpointing, interrupt/resume, streaming) inside `agent-orchestration`. |
| **Qdrant** | `qdrant/qdrant` + `qdrant-client` | Apache-2.0 | **ADOPT (Service + SDK)** | Vector store for `knowledge-rag` with payload filtering, tenant/candidate isolation, hybrid dense+sparse retrieval. |
| **NATS / JetStream** | `nats-io/nats-server` + `nats-py` | Apache-2.0 | **ADOPT (Infra + SDK)** | NATS Core req/reply and JetStream durable events/jobs across services. |
| **Hermes Agent** | `NousResearch/hermes-agent` | MIT (verify exact commit before code copy) | **SELECTIVE PATTERN REUSE** | Study tool registry, subagent isolation, persistent memory, and terminal/execution boundaries; implement clean internal `AgentRuntime` & `ToolRegistry` adapters rather than vendoring the whole repo. |
| **Browser Use** | `browser-use/browser-use` | MIT | **ADOPT (Optional Adapter)** | Isolated browser research adapter inside `research` service for authorized public web pages with robots/ToS/SSRF guards. |
| **Ragas** | `vibrantlabsai/ragas` | Apache-2.0 | **ADOPT (Eval SDK)** | Offline/CI RAG evaluation (faithfulness, context relevance, answer relevance) in `evaluation` and test suites. |
| **Langfuse** | `langfuse/langfuse` | MIT (client SDK) | **ADOPT (Observability Adapter)** | LLM/agent tracing, prompt versioning, token & cost tracking via optional adapter (no-op fallback when unconfigured). |
| **Microsoft Agent Framework** | `microsoft/agent-framework` | MIT | **REJECT (Duplicate)** | Do not introduce a second orchestration runtime alongside LangGraph (per Part 2 & ADR-0007). |
| **Unstructured / pypdf / pdfplumber / python-docx** | Various | Apache-2.0 / MIT | **ADOPT (SDK)** | Lightweight `pdfplumber` + `python-docx` + `pypdf` for CPU/16GB RAM profile; optional Unstructured API adapter. |
| **PyJWT / cryptography** | `jpadilla/pyjwt` | MIT | **ADOPT (SDK)** | Standard RFC 7519 HMAC-SHA256 / RS256 JWT signing & verification replacing broken custom base64/sha256 code. |

## Rules Enforced
- Prefer official PyPI SDKs and stable APIs over copying internal source trees.
- Wrap every external dependency behind a clean adapter in `packages/shared-python/` or the owning service's `infrastructure/` layer.
- Pin versions and record provenance in `docs/opensource/COMPONENT_PROVENANCE.md` and `THIRD_PARTY_NOTICES.md`.
