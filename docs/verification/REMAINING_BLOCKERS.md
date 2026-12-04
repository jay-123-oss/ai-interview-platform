# Remaining Blockers

1. **External LLM Quota / Rate Limit (`BLOCKED_EXTERNAL_CREDENTIAL`):**
   - `LLM_PROVIDER=Mistral` with configured `LLM_API_KEY` returned `429 Too Many Requests` from `https://api.mistral.ai/v1/chat/completions`.
   - `LLMGateway` automatically falls back to `DETERMINISTIC_FALLBACK` (`is_production_ai=False`) so development/tests remain functional without faking real AI.
2. **External Embeddings (`BLOCKED_EXTERNAL_CREDENTIAL`):**
   - `EMBEDDING_BASE_URL` is not configured; `knowledge-rag` reports `embedding_degraded=True` (`DETERMINISTIC_FALLBACK` vectors).
3. **Live ASR/TTS Audio Providers (`BLOCKED_EXTERNAL_CREDENTIAL`):**
   - `realtime-interview` adapters are implemented and unit-tested, but live audio transcription/synthesis requires valid `ASR_API_KEY` and `TTS_API_KEY` for OpenAI/Deepgram/ElevenLabs endpoints.
4. **Cloud Object Storage (`S3_*`):**
   - `S3_ENDPOINT`, `S3_BUCKET`, `S3_ACCESS_KEY`, `S3_SECRET_KEY` are empty; `file-media` and `resume-document` use local filesystem storage.
5. **`.env.example` Hygiene:**
   - Real keys were placed in `.env.example` by the user; they should be cleared from `.env.example` before committing to Git (keep them only in `.env`).
