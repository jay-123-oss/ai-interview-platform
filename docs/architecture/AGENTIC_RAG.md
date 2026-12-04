# Agentic RAG Architecture (`apps/services/knowledge-rag`)

## Pipeline
1. **Ingestion (`POST /v1/rag/ingest`)**:
   - Scans content with `Guardrails.scan_untrusted_text`.
   - Computes SHA-256 `content_hash` to deduplicate within `(access_policy, user_id)`.
   - Applies structure-aware, section-aware, code-aware, and table-aware chunking (`src/chunking.py`).
   - Generates embeddings via `EmbeddingProvider` (`src/embeddings.py`) with model/version/dimension tracking.
   - Persists document & chunk metadata in PostgreSQL (`knowledge_documents`, `knowledge_chunks`) and vectors + payloads in Qdrant (`interview_knowledge_v1`).
2. **Adaptive Retrieval (`POST /v1/rag/query`)**:
   - Queries `global`, `company`, `job_role`, and `candidate_private` (strictly filtered by `user_id == current_user.user_id`) separately.
   - Computes hybrid score combining Qdrant cosine similarity and lexical overlap.
   - Evaluates sufficiency; if below threshold, reformulates query up to `max_loops`.
   - Wraps retrieved chunks in `<UNTRUSTED_DOCUMENT>` markers and returns grounded answer with verifiable citations (`document_id`, `chunk_id`, `source_title`, `trust_level`, `score`).
