"""Unit tests for api-gateway edge auth, rate limiting, and routing."""

from __future__ import annotations

from fastapi.testclient import TestClient

from shared_python.security import create_access_token
from src.main import RateLimiter, app

client = TestClient(app)


def test_gateway_blocks_unauthenticated_protected_routes() -> None:
    resp = client.get("/api/profiles/v1/profiles")
    assert resp.status_code == 401
    assert "X-Correlation-ID" in resp.headers


def test_gateway_unknown_service_returns_404() -> None:
    token = create_access_token(user_id="00000000-0000-0000-0000-000000000001")
    resp = client.get(
        "/api/nonexistent/foo",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 404


def test_rate_limiter_enforces_limit() -> None:
    rl = RateLimiter(max_requests=3, window_seconds=60)
    key = "test_ip:auth"
    assert rl.allow(key)[0] is True
    assert rl.allow(key)[0] is True
    assert rl.allow(key)[0] is True
    allowed, remaining = rl.allow(key)
    assert allowed is False
    assert remaining == 0
