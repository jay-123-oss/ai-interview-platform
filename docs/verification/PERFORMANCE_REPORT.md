# Performance & Concurrency Report

**Measured Environment:** Linux CPU-only host, PostgreSQL (`interview-postgres-1` port `5433`), Qdrant (`infra-qdrant-1` port `6333`), Python 3.14.4.  
**Benchmark Script:** `scripts/benchmark_performance.py`

## Measured Results
| Metric | p50 | p95 | Mean | Notes |
|---|---|---|---|---|
| PostgreSQL `SELECT 1` round-trip (20 samples) | 1.02 ms | 22.17 ms | — | Pooled via `psycopg_pool` |
| LangGraph durable turn (5 concurrent workers, 15 runs) | 98.84 ms | 152.70 ms | 107.97 ms | Includes Postgres checkpoint read/write |
| Agentic RAG `/v1/rag/query` (5 samples) | 1008.94 ms | 1519.76 ms | — | Includes Qdrant query + LLM 429 retry/fallback |
| Max Process RSS Memory | — | — | 484.53 MB | Single-process multi-service TestClient |
