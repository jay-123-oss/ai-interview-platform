# Component Provenance

Tracks all external open-source packages and adapted patterns used in this repository.

| Component | Source URL | License | Integration Type | Target Location |
|---|---|---|---|---|
| FastAPI | https://github.com/fastapi/fastapi | MIT | Official PyPI SDK | All services |
| Pydantic | https://github.com/pydantic/pydantic | MIT | Official PyPI SDK | All services + `packages/shared-python` |
| psycopg / psycopg2 | https://github.com/psycopg/psycopg | LGPL-3.0 / BSD | Official PyPI SDK | `packages/shared-python` |
| nats-py | https://github.com/nats-io/nats.py | Apache-2.0 | Official PyPI SDK | `packages/shared-python`, services |
| qdrant-client | https://github.com/qdrant/qdrant-client | Apache-2.0 | Official PyPI SDK | `knowledge-rag` |
| langgraph | https://github.com/langchain-ai/langgraph | MIT | Official PyPI SDK | `agent-orchestration` |
| pdfplumber | https://github.com/jsvine/pdfplumber | MIT | Official PyPI SDK | `resume-document` |
| python-docx | https://github.com/python-openxml/python-docx | MIT | Official PyPI SDK | `resume-document` |
| bcrypt | https://github.com/pyca/bcrypt | Apache-2.0 | Official PyPI SDK | `auth-identity` |
| PyJWT | https://github.com/jpadilla/pyjwt | MIT | Official PyPI SDK | `packages/shared-python` |
| langfuse | https://github.com/langfuse/langfuse-python | MIT | Official PyPI SDK (adapter) | `packages/shared-python` |
| ragas | https://github.com/vibrantlabsai/ragas | Apache-2.0 | Official PyPI SDK (eval) | `evaluation` / tests |
| hermes-agent patterns | https://github.com/NousResearch/hermes-agent | MIT | Pattern inspiration (no code copied) | `packages/shared-python/agent_runtime` |
