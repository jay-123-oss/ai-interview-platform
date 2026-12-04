"""Performance & concurrency benchmark measuring actual latency and RSS memory."""

from __future__ import annotations

import os
import resource
import statistics
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("NO_PROXY", "localhost,127.0.0.1")
os.environ.setdefault("no_proxy", "localhost,127.0.0.1")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from fastapi.testclient import TestClient  # noqa: E402
from shared_python.db import get_conn  # noqa: E402
from shared_python.security import create_access_token  # noqa: E402


def _load(svc: str) -> TestClient:
    svc_dir = os.path.join(ROOT, "apps", "services", svc)
    for mod in list(sys.modules.keys()):
        if mod == "src" or mod.startswith("src.") or mod in ("api", "domain", "application", "infrastructure") or mod.startswith(("api.", "domain.", "application.", "infrastructure.")):
            del sys.modules[mod]
    for p in list(sys.path):
        if "/apps/services/" in p:
            sys.path.remove(p)
    sys.path.insert(0, svc_dir)
    sys.path.insert(0, os.path.join(svc_dir, "src"))
    import importlib
    return TestClient(importlib.import_module("src.main").app)


def _pct(vals: list[float], p: float) -> float:
    s = sorted(vals)
    idx = min(len(s) - 1, int(len(s) * p))
    return round(s[idx], 2)


def main() -> None:
    # 1. PostgreSQL round-trip latency
    db_lat: list[float] = []
    for _ in range(20):
        t0 = time.monotonic()
        with get_conn() as conn:
            conn.execute("SELECT 1").fetchone()
        db_lat.append((time.monotonic() - t0) * 1000)

    # 2. LangGraph durable turn latency (sequential + concurrent)
    orch_c = _load("agent-orchestration")
    tok = create_access_token(user_id="00000000-0000-0000-0000-000000000001")

    def one_turn(i: int) -> float:
        t0 = time.monotonic()
        r = orch_c.post(
            "/v1/orchestrate/turn",
            headers={"Authorization": f"Bearer {tok}"},
            json={
                "session_id": f"bench_{uuid.uuid4().hex[:8]}_{i}",
                "job_role": "Backend Engineer",
                "difficulty": "intermediate",
                "turn_index": 1,
                "candidate_answer": "We used PostgreSQL MVCC and Redis caching with circuit breakers for reliability.",
            },
        )
        assert r.status_code == 200
        return (time.monotonic() - t0) * 1000

    with ThreadPoolExecutor(max_workers=5) as pool:
        orch_lat = list(pool.map(one_turn, range(15)))

    # 3. RAG query latency
    rag_c = _load("knowledge-rag")
    rag_lat: list[float] = []
    for _ in range(5):
        t0 = time.monotonic()
        r = rag_c.post("/v1/rag/query", headers={"Authorization": f"Bearer {tok}"}, json={"query": "PostgreSQL MVCC", "top_k": 3})
        assert r.status_code == 200
        rag_lat.append((time.monotonic() - t0) * 1000)

    rss_mb = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 2)
    print(f"DB_LATENCY_MS: p50={_pct(db_lat, 0.5)} p95={_pct(db_lat, 0.95)}")
    print(f"ORCH_CONCURRENT_5_MS: p50={_pct(orch_lat, 0.5)} p95={_pct(orch_lat, 0.95)} mean={round(statistics.mean(orch_lat), 2)}")
    print(f"RAG_QUERY_MS: p50={_pct(rag_lat, 0.5)} p95={_pct(rag_lat, 0.95)}")
    print(f"MAX_RSS_MB: {rss_mb}")


if __name__ == "__main__":
    main()
