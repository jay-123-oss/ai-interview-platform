# Service standard layout

Every service in `apps/services/<name>` follows:

```
<service>/
├── src/
│   ├── api/            # REST + gRPC endpoints
│   ├── domain/         # entities + business logic
│   ├── application/    # use cases / orchestration
│   ├── infrastructure/ # DB, messaging, external adapters
│   ├── events/         # publishers + consumers
│   ├── schemas/        # request/response validation
│   ├── config/         # settings
│   └── main.py
├── migrations/
├── tests/{unit,integration,contract}/
├── Dockerfile
├── pyproject.toml
├── .env.example
└── README.md
```

## Per-service requirements
- Independent lifecycle + health check (`/healthz`).
- Own DB schema (see data-ownership map).
- Versioned contracts (REST `/v1`, protobuf packages, NATS subjects with version).
- Structured logs with correlation IDs; OTel tracing.
- AuthN (OIDC/JWT) + AuthZ (RBAC/OPA) on every endpoint/consumer.
- Unit + integration + contract tests.
- Never access another service's tables.