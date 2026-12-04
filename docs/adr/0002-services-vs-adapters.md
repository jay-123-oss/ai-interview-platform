# ADR-0002: Service-per-domain decomposition

**Status:** Accepted

## Context
PRD lists 15 capabilities. Need independent lifecycles + data ownership without
over-fragmenting early.

## Decision
15 services aligned to bounded contexts (see ARCHITECTURE §3). Each has own DB
schema, health checks, versioned contracts, tests, Dockerfile.

## Consequences
- Clear ownership; independent scaling.
- Operational overhead → mitigated by lightweight local profile (ADR-0008) and
  running only active services in dev.
- Cross-service needs go through API/events, never shared tables (ADR-0005).