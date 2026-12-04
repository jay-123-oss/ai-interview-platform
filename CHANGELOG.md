# Changelog

## [Unreleased] — Phase 1: Foundation

### Added
- Monorepo structure (apps/services, packages, infra, docs, scripts).
- Architecture: `docs/ARCHITECTURE.md`, `docs/REQUIREMENTS.md`.
- ADRs 0001–0008.
- Contracts: service template, NATS subjects, DB ownership map, agent registry.
- 15 service scaffolds (FastAPI health stub, pyproject, Dockerfile, tests, .env.example).
- Lightweight dev Docker Compose (postgres/redis/nats/qdrant) + root .env.example.
- OSS registry stub.