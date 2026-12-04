# ADR-0005: Per-service DB ownership

**Status:** Accepted

## Context
Need isolation + independent evolution.

## Decision
Each service owns its schema (owning service name in DB-ownership map). One
PostgreSQL server hosts multiple schemas/databases in dev; production may split.
**No cross-service table reads/writes.** Data shared only via events/APIs.

## Consequences
- Loose coupling; independent migrations.
- Need data replication via events for read models (analytics).
- Enforced in review + lint rules.