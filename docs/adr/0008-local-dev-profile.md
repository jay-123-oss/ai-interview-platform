# ADR-0008: Lightweight local dev, selective services

**Status:** Accepted

## Context
Dev machine ~16 GB RAM. Full stack (15 services + Temporal + Keycloak + Neo4j +
Qdrant + monitoring) cannot run at once.

## Decision
- `infra/docker-compose.dev.yml` runs only datastores (postgres, redis, nats, qdrant).
- Services under active development run as local processes (`uvicorn`/`next dev`).
- External LLM via provider abstraction (no local model required).
- Optional components (Temporal, Keycloak, Neo4j, Langfuse) added per-phase profiles.

## Consequences
- Low RAM footprint.
- Dev must opt-in to heavier components when a phase needs them.