"""End-to-End Candidate Journey & Cross-User Security Verification Script."""

from __future__ import annotations

import io
import os
import sys
import time
import uuid

os.environ.setdefault("NO_PROXY", "localhost,127.0.0.1")
os.environ.setdefault("no_proxy", "localhost,127.0.0.1")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from fastapi.testclient import TestClient  # noqa: E402


def _load_app(service_name: str):
    svc_dir = os.path.join(ROOT, "apps", "services", service_name)
    src_dir = os.path.join(svc_dir, "src")
    # Clear conflicting 'src' / 'api' / 'infrastructure' modules between services
    for mod in list(sys.modules.keys()):
        if mod == "src" or mod.startswith("src.") or mod in ("api", "domain", "application", "infrastructure") or mod.startswith(("api.", "domain.", "application.", "infrastructure.")):
            del sys.modules[mod]
    for p in list(sys.path):
        if "/apps/services/" in p:
            sys.path.remove(p)
    sys.path.insert(0, svc_dir)
    sys.path.insert(0, src_dir)
    import importlib
    mod = importlib.import_module("src.main")
    return TestClient(mod.app)


def main() -> None:
    t0 = time.monotonic()
    auth_c = _load_app("auth-identity")
    email_a = f"e2e_a_{uuid.uuid4().hex[:8]}@example.com"
    email_b = f"e2e_b_{uuid.uuid4().hex[:8]}@example.com"
    pw = "StrongPass123!"

    # 1. Register two candidates
    reg_a = auth_c.post("/auth/register", json={"email": email_a, "password": pw, "full_name": "Alice E2E"})
    reg_b = auth_c.post("/auth/register", json={"email": email_b, "password": pw, "full_name": "Bob E2E"})
    assert reg_a.status_code == 201 and reg_b.status_code == 201
    tok_a = reg_a.json()["access_token"]
    tok_b = reg_b.json()["access_token"]
    hdr_a = {"Authorization": f"Bearer {tok_a}"}
    hdr_b = {"Authorization": f"Bearer {tok_b}"}

    try:
        # 2. Profile + cross-user isolation
        prof_c = _load_app("user-profile")
        p_res = prof_c.post(
            "/v1/profiles",
            headers=hdr_a,
            json={"personal_info": {"first_name": "Alice", "target_role": "Backend Engineer"}, "skills": {"python": "expert"}},
        )
        assert p_res.status_code == 201
        pid = p_res.json()["profile"]["id"]
        assert prof_c.get(f"/v1/profiles/{pid}", headers=hdr_b).status_code == 403

        # 3. Resume upload + review
        res_c = _load_app("resume-document")
        up = res_c.post(
            "/api/v1/resume/upload",
            headers=hdr_a,
            files={"file": ("alice.txt", io.BytesIO(b"Skills: Python, FastAPI, PostgreSQL, Docker"), "text/plain")},
        )
        assert up.status_code == 201
        doc_id = up.json()["document"]["id"]
        rev = res_c.put(f"/api/v1/resume/{doc_id}/review", headers=hdr_a, json={"skills": [{"name": "python"}]})
        assert rev.status_code == 200

        # 4. Skills consolidation
        sk_c = _load_app("skills-intelligence")
        sk = sk_c.post("/v1/assess-skills", json={"candidate_id": pid, "claimed_skills": [{"name": "python", "proficiency": 0.9}]})
        assert sk.status_code == 200

        # 5. Company & Research
        comp_c = _load_app("company-job")
        co = comp_c.post("/v1/companies", headers=hdr_a, json={"name": f"E2ECo_{uuid.uuid4().hex[:6]}", "industry": "AI"})
        assert co.status_code == 201

        rs_c = _load_app("research")
        rs = rs_c.post("/v1/research/company-role", headers=hdr_a, json={"company_name": "E2ECo", "job_role": "Backend Engineer"})
        assert rs.status_code == 201

        # 6. RAG ingest + query + isolation
        rag_c = _load_app("knowledge-rag")
        marker = f"e2e_marker_{uuid.uuid4().hex[:6]}"
        ing = rag_c.post(
            "/v1/rag/ingest",
            headers=hdr_a,
            json={"source_title": "Alice Notes", "content": f"Built {marker} microservice.", "access_policy": "candidate_private"},
        )
        assert ing.status_code == 201
        q_b = rag_c.post("/v1/rag/query", headers=hdr_b, json={"query": marker})
        assert q_b.status_code == 200
        assert not any(c["source_title"] == "Alice Notes" for c in q_b.json()["citations"])

        # 7. Interview start -> answer -> pause -> resume -> end
        int_c = _load_app("interview-mgmt")
        st = int_c.post("/v1/interviews", headers=hdr_a, json={"job_role": "Backend Engineer", "interview_type": "technical"})
        assert st.status_code == 201
        sid = st.json()["session"]["id"]
        ans = int_c.post(
            f"/v1/interviews/{sid}/answer",
            headers=hdr_a,
            json={"answer": "We used PostgreSQL MVCC and Redis caching with circuit breakers and idempotency keys across services."},
        )
        assert ans.status_code == 200
        assert int_c.post(f"/v1/interviews/{sid}/pause", headers=hdr_a).status_code == 200
        assert int_c.post(f"/v1/interviews/{sid}/resume", headers=hdr_a).status_code == 200
        assert int_c.post(f"/v1/interviews/{sid}/end", headers=hdr_a).status_code == 200

        # 8. Evaluation + Career + Analytics + Notification
        ev_c = _load_app("evaluation")
        ev = ev_c.post(
            "/answers/evaluate",
            headers=hdr_a,
            json={
                "question_id": "q1",
                "question_type": "technical",
                "candidate_answer": "PostgreSQL MVCC provides snapshot isolation because transactions read consistent versions.",
                "question_context": {},
                "expected_concepts": ["MVCC", "snapshot"],
                "candidate_knowledge_map": {},
                "interview_session_id": sid,
            },
        )
        assert ev.status_code == 200

        car_c = _load_app("career-intel")
        car = car_c.post(
            "/career/coach",
            headers=hdr_a,
            json={"candidate_profile": {"intelligence_profile": {"gap_analysis": {"missing_skills": ["kubernetes"]}}}, "performance_analytics": {"score_history": [75, 82]}},
        )
        assert car.status_code == 200

        ana_c = _load_app("analytics")
        ov = ana_c.get("/v1/analytics/overview", headers=hdr_a)
        assert ov.status_code == 200
        assert ov.json()["completed_interviews"] >= 1

        not_c = _load_app("notification")
        nf = not_c.post("/v1/notifications", headers=hdr_a, json={"title": "Report Ready", "body": "Your evaluation is ready."})
        assert nf.status_code == 201

        elapsed = round(time.monotonic() - t0, 2)
        print(f"E2E_JOURNEY_PASSED in {elapsed}s")
    finally:
        auth_c = _load_app("auth-identity")
        auth_c.delete("/auth/account", headers=hdr_a)
        auth_c.delete("/auth/account", headers=hdr_b)


if __name__ == "__main__":
    main()
