"""knowledge-rag service: Ingestion, Qdrant Hybrid Retrieval, and Agentic RAG workflow."""

from __future__ import annotations

import hashlib
import json
import uuid
from typing import Any, Literal, Optional

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, FieldCondition, Filter, MatchValue, PointStruct, VectorParams

from shared_python.agent_runtime import Guardrails
from shared_python.config import get_settings
from shared_python.db import check_db_health, get_conn
from shared_python.llm_gateway import LLMGateway
from shared_python.security import UserContext, get_current_user

from .chunking import chunk_document
from .embeddings import EmbeddingProvider

app = FastAPI(title="knowledge-rag", version="1.0.0")

COLLECTION_NAME = "interview_knowledge_v1"
_embedder = EmbeddingProvider()
_llm = LLMGateway()


def _get_qdrant() -> QdrantClient:
    client = QdrantClient(url=get_settings().qdrant_url, timeout=5.0)
    collections = {c.name for c in client.get_collections().collections}
    if COLLECTION_NAME not in collections:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=_embedder.config.dimensions,
                distance=Distance.COSINE,
            ),
        )
    return client


class IngestRequest(BaseModel):
    source_type: str = "technical_doc"
    source_title: str
    source_url: Optional[str] = None
    content: str = Field(min_length=1)
    access_policy: Literal["global", "company", "job_role", "candidate_private"] = "global"
    trust_level: Literal[
        "official_primary", "reputable_secondary", "community", "unverified"
    ] = "reputable_secondary"
    company_id: Optional[str] = None
    job_role_id: Optional[str] = None
    skill_tags: list[str] = Field(default_factory=list)


class RAGQueryRequest(BaseModel):
    query: str = Field(min_length=2)
    top_k: int = Field(default=5, ge=1, le=20)
    company_id: Optional[str] = None
    job_role_id: Optional[str] = None
    include_candidate_private: bool = True
    max_loops: int = Field(default=2, ge=1, le=4)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "knowledge-rag"}


@app.get("/readyz")
def readyz() -> dict:
    db_ok = check_db_health()
    qdrant_ok = False
    try:
        _get_qdrant()
        qdrant_ok = True
    except Exception:
        pass
    return {
        "status": "ready" if (db_ok and qdrant_ok) else "degraded",
        "service": "knowledge-rag",
        "depends": {"postgres": db_ok, "qdrant": qdrant_ok},
        "embedding_provider_mode": _embedder.provider_mode,
        "embedding_degraded": _embedder.is_degraded,
    }


@app.post("/v1/rag/ingest", status_code=status.HTTP_201_CREATED)
def ingest_document(
    req: IngestRequest,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    """Ingest, deduplicate, structure-chunk, embed, and index a document."""
    Guardrails.scan_untrusted_text(req.content)
    content_hash = hashlib.sha256(req.content.encode("utf-8")).hexdigest()
    owner_user_id = current_user.user_id if req.access_policy == "candidate_private" else None

    with get_conn() as conn:
        existing = conn.execute(
            """
            SELECT id::text FROM knowledge_documents
            WHERE content_hash = %s AND access_policy = %s
              AND (user_id IS NOT DISTINCT FROM %s::uuid)
            """,
            (content_hash, req.access_policy, owner_user_id),
        ).fetchone()
        if existing:
            return {"status": "duplicate_skipped", "document_id": existing["id"]}

        doc_row = conn.execute(
            """
            INSERT INTO knowledge_documents (
                user_id, source_type, source_url, source_title,
                company_id, job_role_id, skill_tags, content_hash,
                access_policy, trust_level
            ) VALUES (
                %s::uuid, %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s
            )
            RETURNING id::text
            """,
            (
                owner_user_id,
                req.source_type,
                req.source_url,
                req.source_title,
                req.company_id,
                req.job_role_id,
                json.dumps(req.skill_tags),
                content_hash,
                req.access_policy,
                req.trust_level,
            ),
        ).fetchone()
        doc_id = doc_row["id"]

        chunks = chunk_document(req.content)
        vectors = _embedder.embed_texts([c.content for c in chunks])
        points: list[PointStruct] = []

        for chunk, vec in zip(chunks, vectors):
            chunk_row = conn.execute(
                """
                INSERT INTO knowledge_chunks (
                    document_id, user_id, chunk_index, section, chunk_type, content, metadata
                ) VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s, %s::jsonb)
                RETURNING id::text
                """,
                (
                    doc_id,
                    owner_user_id,
                    chunk.chunk_index,
                    chunk.section,
                    chunk.chunk_type,
                    chunk.content,
                    json.dumps({"source_title": req.source_title}),
                ),
            ).fetchone()
            chunk_id = chunk_row["id"]
            points.append(
                PointStruct(
                    id=chunk_id,
                    vector=vec,
                    payload={
                        "document_id": doc_id,
                        "chunk_id": chunk_id,
                        "user_id": owner_user_id or "",
                        "access_policy": req.access_policy,
                        "source_type": req.source_type,
                        "source_title": req.source_title,
                        "source_url": req.source_url or "",
                        "trust_level": req.trust_level,
                        "company_id": req.company_id or "",
                        "job_role_id": req.job_role_id or "",
                        "section": chunk.section,
                        "chunk_type": chunk.chunk_type,
                        "content": chunk.content,
                    },
                )
            )

    qdrant = _get_qdrant()
    if points:
        qdrant.upsert(collection_name=COLLECTION_NAME, points=points)

    return {
        "status": "indexed",
        "document_id": doc_id,
        "chunks_indexed": len(points),
        "embedding_model": _embedder.config.model_name,
        "embedding_dimensions": _embedder.config.dimensions,
    }


def _lexical_score(query: str, text: str) -> float:
    q_terms = {t.lower() for t in query.split() if len(t) > 2}
    if not q_terms:
        return 0.0
    t_lower = text.lower()
    hits = sum(1 for t in q_terms if t in t_lower)
    return hits / len(q_terms)


@app.post("/v1/rag/query")
async def agentic_rag_query(
    req: RAGQueryRequest,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    """Adaptive Agentic RAG: dense + lexical hybrid search, isolation, reranking, and citations."""
    qdrant = _get_qdrant()
    query_text = req.query
    collected: dict[str, dict[str, Any]] = {}

    for loop_idx in range(req.max_loops):
        q_vec = _embedder.embed_texts([query_text])[0]
        # Fetch global + own candidate_private separately to guarantee strict isolation
        policies_to_query: list[tuple[str, str | None]] = [("global", None)]
        if req.company_id:
            policies_to_query.append(("company", None))
        if req.job_role_id:
            policies_to_query.append(("job_role", None))
        if req.include_candidate_private:
            policies_to_query.append(("candidate_private", current_user.user_id))

        for policy, uid in policies_to_query:
            must_conditions = [
                FieldCondition(key="access_policy", match=MatchValue(value=policy))
            ]
            if uid is not None:
                must_conditions.append(
                    FieldCondition(key="user_id", match=MatchValue(value=uid))
                )
            hits = qdrant.query_points(
                collection_name=COLLECTION_NAME,
                query=q_vec,
                query_filter=Filter(must=must_conditions),
                limit=req.top_k,
            ).points
            for h in hits:
                p = h.payload or {}
                cid = str(p.get("chunk_id", h.id))
                lex = _lexical_score(req.query, p.get("content", ""))
                # Hybrid RRF-style score combining vector similarity + lexical overlap
                hybrid_score = round(0.65 * float(h.score) + 0.35 * lex, 4)
                if cid not in collected or hybrid_score > collected[cid]["score"]:
                    collected[cid] = {
                        "chunk_id": cid,
                        "document_id": p.get("document_id"),
                        "source_title": p.get("source_title"),
                        "source_url": p.get("source_url"),
                        "trust_level": p.get("trust_level"),
                        "access_policy": p.get("access_policy"),
                        "section": p.get("section"),
                        "content": p.get("content", ""),
                        "score": hybrid_score,
                    }

        top_hits = sorted(collected.values(), key=lambda x: x["score"], reverse=True)[: req.top_k]
        if top_hits and top_hits[0]["score"] >= 0.35:
            break
        # Reformulate query for next loop
        query_text = f"{req.query} architecture implementation details"

    ranked = sorted(collected.values(), key=lambda x: x["score"], reverse=True)[: req.top_k]
    sufficiency = round(ranked[0]["score"], 3) if ranked else 0.0

    context_blocks = [
        Guardrails.wrap_untrusted_document(
            r["document_id"] or r["chunk_id"], r["content"]
        )
        for r in ranked
    ]
    llm_resp = await _llm.complete(
        messages=[
            {
                "role": "system",
                "content": "Answer strictly from the provided evidence blocks. Cite source_title.",
            },
            {
                "role": "user",
                "content": f"Question: {req.query}\n\nEvidence:\n" + "\n".join(context_blocks),
            },
        ],
        tier="balanced",
    )

    citations = [
        {
            "document_id": r["document_id"],
            "chunk_id": r["chunk_id"],
            "source_title": r["source_title"],
            "source_url": r["source_url"],
            "trust_level": r["trust_level"],
            "score": r["score"],
        }
        for r in ranked
    ]

    return {
        "query": req.query,
        "answer": llm_resp.content,
        "citations": citations,
        "sufficiency_score": sufficiency,
        "loops_executed": loop_idx + 1,
        "provider": llm_resp.provider,
        "provider_mode": llm_resp.provider_mode,
        "embedding_provider_mode": _embedder.provider_mode,
        "is_production_ai": llm_resp.is_production_ai and not _embedder.is_degraded,
    }


@app.delete("/v1/rag/documents/{document_id}")
def delete_rag_document(
    document_id: str,
    current_user: UserContext = Depends(get_current_user),
) -> dict:
    """Delete document from PostgreSQL and its vectors from Qdrant with ownership check."""
    with get_conn() as conn:
        doc = conn.execute(
            "SELECT user_id::text, access_policy FROM knowledge_documents WHERE id = %s::uuid",
            (document_id,),
        ).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        if doc["access_policy"] == "candidate_private":
            if current_user.role != "admin" and doc["user_id"] != current_user.user_id:
                raise HTTPException(status_code=403, detail="Access denied")
        elif current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Admin role required to delete shared knowledge")

        chunk_rows = conn.execute(
            "SELECT id::text FROM knowledge_chunks WHERE document_id = %s::uuid",
            (document_id,),
        ).fetchall()
        chunk_ids = [r["id"] for r in chunk_rows]
        conn.execute("DELETE FROM knowledge_documents WHERE id = %s::uuid", (document_id,))

    if chunk_ids:
        qdrant = _get_qdrant()
        qdrant.delete(collection_name=COLLECTION_NAME, points_selector=chunk_ids)

    return {"status": "deleted", "document_id": document_id, "vectors_deleted": len(chunk_ids)}
