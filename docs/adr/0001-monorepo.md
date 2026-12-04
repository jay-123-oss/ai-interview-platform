# ADR-0001: Monorepo with independent deployments

**Status:** Accepted

## Context
15 services + frontend + shared contracts. Need code sharing without coupling
deploys.

## Decision
Single monorepo. Each service in `apps/services/<name>` is independently buildable
and deployable (own Dockerfile). Shared code in `packages/`. Frontend in `apps/web`.

## Consequences
- Atomic cross-cutting changes; simpler local dev.
- Requires tooling to enforce boundaries (no cross-service imports except packages).
- CI builds only changed services.