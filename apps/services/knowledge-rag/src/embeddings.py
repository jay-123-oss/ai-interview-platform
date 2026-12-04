"""Provider-independent embedding abstraction with dimension & version tracking."""

from __future__ import annotations

import hashlib
import math
import os
from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class EmbeddingModelConfig:
    model_name: str
    model_version: str
    dimensions: int


class EmbeddingProvider:
    """Generates embeddings via OpenAI-compatible API or deterministic local hash fallback."""

    def __init__(self, config: EmbeddingModelConfig | None = None) -> None:
        self.config = config or EmbeddingModelConfig(
            model_name=os.getenv("EMBEDDING_MODEL", "local-hash-v1"),
            model_version="1.0",
            dimensions=int(os.getenv("EMBEDDING_DIMS", "128")),
        )

    @property
    def provider_mode(self) -> str:
        if os.getenv("LLM_API_KEY", "") and os.getenv("EMBEDDING_BASE_URL", ""):
            return "REAL_PROVIDER"
        return "DETERMINISTIC_FALLBACK"

    @property
    def is_degraded(self) -> bool:
        return self.provider_mode != "REAL_PROVIDER"

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        api_key = os.getenv("LLM_API_KEY", "")
        emb_url = os.getenv("EMBEDDING_BASE_URL", "")
        if api_key and emb_url:
            r = httpx.post(
                f"{emb_url.rstrip('/')}/embeddings",
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": self.config.model_name, "input": texts},
                timeout=20.0,
            )
            r.raise_for_status()
            vecs = [item["embedding"] for item in r.json()["data"]]
            for v in vecs:
                if len(v) != self.config.dimensions:
                    raise ValueError(
                        f"Embedding dimension mismatch: expected {self.config.dimensions}, got {len(v)}"
                    )
            return vecs
        return [self._deterministic_embed(t) for t in texts]

    def _deterministic_embed(self, text: str) -> list[float]:
        """CPU-only deterministic unit-normalized n-gram projection for local dev/testing."""
        dims = self.config.dimensions
        vec = [0.0] * dims
        tokens = text.lower().split()
        if not tokens:
            return vec
        for tok in tokens:
            h = hashlib.sha256(tok.encode("utf-8")).digest()
            idx = int.from_bytes(h[:4], "big") % dims
            sign = 1.0 if (h[4] % 2 == 0) else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [round(x / norm, 6) for x in vec]
