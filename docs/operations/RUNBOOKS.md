# Operational Runbooks

## 1. PostgreSQL Recovery (`interview-postgres-1`)
- **Health check:** `docker exec interview-postgres-1 pg_isready -U interview_user -d interview_db`
- **Backup:** `docker exec interview-postgres-1 pg_dump -U interview_user -d interview_db > backup_$(date +%F).sql`
- **Restore:** `docker exec -i interview-postgres-1 psql -U interview_user -d interview_db < backup_YYYY-MM-DD.sql`
- **Migration recovery:** Re-run `./scripts/apply_migrations.sh` (all `007`–`013` migrations use `IF NOT EXISTS`).

## 2. Qdrant Vector Store Recovery (`infra-qdrant-1`)
- **Health check:** `curl --noproxy '*' http://localhost:6333/collections`
- **Recovery:** If Qdrant restarts or loses `interview_knowledge_v1`, `knowledge-rag` recreates the collection automatically on the next `/v1/rag/ingest` or `/v1/rag/query`. Re-index documents from `knowledge_documents` / `knowledge_chunks`.

## 3. NATS JetStream Recovery (`infra-nats-1`)
- **Health check:** `curl --noproxy '*' http://localhost:8222/varz`
- **Behavior on outage:** Services log a warning and continue primary DB transactions; `notifications` remain in `status='queued'` in PostgreSQL for outbox retry.

## 4. LLM / Voice Provider Outage
- **LLM Outage:** `LLMGateway` circuit breaker trips after 5 consecutive failures (`reset_seconds=30`). `health_status()` reports `degraded=True`, `provider_mode="DETERMINISTIC_FALLBACK"`, `is_production_ai=False`.
- **Voice Outage:** `realtime-interview` reports `BLOCKED_EXTERNAL_CREDENTIAL` on ASR/TTS and keeps `text_fallback="AVAILABLE"`.
