# ADR-0007: OSS reuse & license compliance

**Status:** Accepted

## Context
Build prompt requires reusing mature OSS (Hermes, LangGraph, Temporal, NATS, Qdrant,
Unstructured, Keycloak, OTel, Langfuse, OPA) before custom builds.

## Decision
For each dependency, before adoption:
1. Inspect official repo + current release.
2. Verify maintenance + compatibility.
3. Inspect license; record required notices.
4. Evaluate security + transitive deps.
5. Check resource needs.
6. Write an integration adapter (no blind full-repo copy).
7. Document reused vs custom in `docs/oss-registry.md`.

Never introduce duplicate orchestration systems.

## Consequences
- Compliance + auditability.
- Upfront research cost per dependency.