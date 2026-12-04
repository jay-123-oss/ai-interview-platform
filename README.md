# AI-Powered Agentic Interview & Career Intelligence Platform

Production-grade, modular AI interview platform: autonomous multi-agent interviews,
agentic RAG research, persistent memory, and career intelligence.

> Status: **Phase 1 — Foundation (architecture & scaffolding in progress).**
> This repository is being built incrementally. See `docs/ARCHITECTURE.md` and
> `docs/adr/` for the design. No service is marked "done" until it has real
> implementation + tests.

## Monorepo layout

```
/
├── apps/                  # Deployable applications
│   ├── web/               # Next.js frontend
│   └── services/          # 15 backend microservices (Python/FastAPI)
├── packages/              # Shared libraries
│   ├── contracts/         # Protobuf + NATS subject schemas (versioned)
│   ├── shared-python/     # Common Python utils (config, logging, errors)
│   └── shared-ui/         # Shared UI components / design tokens
├── infra/                 # Docker Compose, local dev, (future) k8s
├── docs/                  # Architecture, ADRs, API, DB, agent specs
└── scripts/               # Dev tooling
```

## Quick start (lightweight local profile)

```bash
cp .env.example .env
docker compose -f infra/docker-compose.dev.yml up -d postgres redis nats qdrant
# services are run individually during early phases (see docs/ARCHITECTURE.md)
```

> Target dev machine: ~16 GB RAM. The full stack is **not** run at once.
> Start with datastores + a few services; scale workers by load.

## Documentation index

| Doc | Purpose |
|---|---|
| `docs/ARCHITECTURE.md` | System + service architecture, comms, data ownership |
| `docs/REQUIREMENTS.md` | Condensed product/functional requirements |
| `docs/adr/` | Architecture Decision Records |
| `docs/contracts/` | NATS subjects, gRPC/REST contracts |
| `docs/agents/` | Agent registry & specifications |
| `CHANGELOG.md` | Progress log |

## License

TBD. Third-party reuse (Hermes, LangGraph, Temporal, NATS, Qdrant, Keycloak,
Unstructured, etc.) must preserve each project's license notices. See ADR-0007.