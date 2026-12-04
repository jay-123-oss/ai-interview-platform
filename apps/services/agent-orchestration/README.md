# agent-orchestration

Part of the AI Agentic Interview Platform. See root `docs/ARCHITECTURE.md`.

- Layout: `docs/contracts/service-template.md`
- Status: **Phase 1 scaffold** — health endpoint only. Real implementation pending.

## Run (dev)
```bash
pip install -e .
uvicorn src.main:app --reload --port 8000
```
