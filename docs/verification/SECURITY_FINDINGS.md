# Security Findings

| ID | Severity | Component | Finding | Status |
|---|---|---|---|---|
| SEC-01 | **HIGH** | `realtime-interview` | `/ws/interview/{session_id}` has no JWT authentication or session ownership verification. Any client can connect to any `session_id`. | Open — fix in Phase 1 |
| SEC-02 | **HIGH** | `evaluation`, `career-intel`, `skills-intelligence` | Core POST endpoints (`/answers/evaluate`, `/career/coach`, `/v1/assess-skills`, `/v1/consolidate`) lack `Depends(get_current_user)` and ownership checks. | Open — fix in Phase 1 |
| SEC-03 | **MEDIUM** | `auth-identity` | `/auth/login` has no per-email brute-force rate limit / temporary lockout counter. | Open — fix in Phase 1 |
| SEC-04 | **MEDIUM** | `research` | Redirect targets are not re-validated against SSRF private IP ranges. | Open — fix in Phase 5 |
| SEC-05 | **MEDIUM** | `shared_python.llm_gateway` | `local_fallback` does not surface `provider_mode="DETERMINISTIC_FALLBACK"` and `is_production_ai=False` flags. | Open — fix in Phase 4 |
| SEC-06 | **PASS** | `auth-identity`, `user-profile`, `resume-document`, `knowledge-rag`, `interview-mgmt`, `file-media`, `notification` | PyJWT HS256 signature verification, `bcrypt` password hashing, and cross-user 403 ownership isolation verified by integration tests. | Verified |
