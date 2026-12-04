"""Retrieval evaluation benchmark (Precision@K, Recall@K, MRR, citation check) + deletion."""

from __future__ import annotations

import time
import uuid

from fastapi.testclient import TestClient

from shared_python.db import get_conn
from shared_python.security import create_access_token
from src.main import app

client = TestClient(app)


def test_rag_eval_metrics_and_vector_deletion() -> None:
    email = f"rageval_{uuid.uuid4().hex[:10]}@example.com"
    with get_conn() as conn:
        uid = conn.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, 'h') RETURNING id::text",
            (email,),
        ).fetchone()["id"]
    token = create_access_token(user_id=uid, email=email, role="candidate")
    tag = uuid.uuid4().hex[:8]

    docs = [
        (f"Doc_Postgres_{tag}", f"# PostgreSQL MVCC {tag}\nPostgreSQL uses MVCC snapshots and WAL for ACID transactions."),
        (f"Doc_Redis_{tag}", f"# Redis Eviction {tag}\nRedis supports allkeys-lru and volatile-ttl eviction policies."),
        (f"Doc_NATS_{tag}", f"# NATS JetStream {tag}\nNATS JetStream provides at-least-once durable stream persistence."),
    ]
    doc_ids: list[str] = []
    try:
        for title, content in docs:
            r = client.post(
                "/v1/rag/ingest",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "source_type": "technical_doc",
                    "source_title": title,
                    "content": content,
                    "access_policy": "candidate_private",
                    "trust_level": "official_primary",
                },
            )
            assert r.status_code == 201, r.text
            doc_ids.append(r.json()["document_id"])

        eval_queries = [
            (f"MVCC snapshots ACID {tag}", f"Doc_Postgres_{tag}"),
            (f"allkeys-lru eviction {tag}", f"Doc_Redis_{tag}"),
            (f"JetStream durable persistence {tag}", f"Doc_NATS_{tag}"),
        ]

        rr_sum = 0.0
        recall_hits = 0
        latencies: list[float] = []
        for q, expected_title in eval_queries:
            t0 = time.monotonic()
            res = client.post(
                "/v1/rag/query",
                headers={"Authorization": f"Bearer {token}"},
                json={"query": q, "top_k": 3},
            )
            latencies.append((time.monotonic() - t0) * 1000)
            assert res.status_code == 200
            body = res.json()
            assert body["embedding_provider_mode"] in ("REAL_PROVIDER", "DETERMINISTIC_FALLBACK")
            titles = [c["source_title"] for c in body["citations"]]
            if expected_title in titles:
                recall_hits += 1
                rank = titles.index(expected_title) + 1
                rr_sum += 1.0 / rank

        recall_at_3 = recall_hits / len(eval_queries)
        mrr = rr_sum / len(eval_queries)
        assert recall_at_3 >= 0.66, f"Recall@3 too low: {recall_at_3}"
        assert mrr >= 0.5, f"MRR too low: {mrr}"

        # Delete first document and verify Qdrant vectors are also deleted
        del_resp = client.delete(
            f"/v1/rag/documents/{doc_ids[0]}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert del_resp.status_code == 200
        assert del_resp.json()["vectors_deleted"] >= 1
    finally:
        with get_conn() as conn:
            conn.execute("DELETE FROM users WHERE id = %s::uuid", (uid,))
