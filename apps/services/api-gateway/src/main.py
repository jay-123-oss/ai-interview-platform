"""api-gateway service: Edge routing, JWT validation, correlation IDs, and rate limiting."""

from __future__ import annotations

import os
import time
import uuid
from collections import defaultdict
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from shared_python.config import get_settings
from shared_python.logging import set_correlation_id
from shared_python.security import decode_token

app = FastAPI(title="api-gateway", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SERVICE_ROUTES: dict[str, str] = {
    "auth": os.getenv("AUTH_SERVICE_URL", "http://127.0.0.1:8011"),
    "profiles": os.getenv("PROFILE_SERVICE_URL", "http://127.0.0.1:8004"),
    "resume": os.getenv("RESUME_SERVICE_URL", "http://127.0.0.1:8001"),
    "skills": os.getenv("SKILLS_SERVICE_URL", "http://127.0.0.1:8002"),
    "agents": os.getenv("AGENT_SERVICE_URL", "http://127.0.0.1:8003"),
    "interviews": os.getenv("INTERVIEW_SERVICE_URL", "http://127.0.0.1:8005"),
    "evaluations": os.getenv("EVALUATION_SERVICE_URL", "http://127.0.0.1:8006"),
    "career": os.getenv("CAREER_SERVICE_URL", "http://127.0.0.1:8007"),
    "analytics": os.getenv("ANALYTICS_SERVICE_URL", "http://127.0.0.1:8008"),
    "companies": os.getenv("COMPANY_SERVICE_URL", "http://127.0.0.1:8009"),
    "research": os.getenv("RESEARCH_SERVICE_URL", "http://127.0.0.1:8010"),
    "rag": os.getenv("RAG_SERVICE_URL", "http://127.0.0.1:8012"),
    "notifications": os.getenv("NOTIFICATION_SERVICE_URL", "http://127.0.0.1:8013"),
    "media": os.getenv("MEDIA_SERVICE_URL", "http://127.0.0.1:8015"),
}

PUBLIC_PREFIXES = (
    "/api/auth/login",
    "/api/auth/register",
    "/api/auth/refresh",
    "/api/auth/password-reset",
    "/api/auth/auth/login",
    "/api/auth/auth/register",
    "/api/auth/auth/refresh",
    "/api/auth/auth/password-reset",
)


class RateLimiter:
    """Sliding-window rate limiter backed by Redis with in-memory fallback."""

    def __init__(self, max_requests: int = 120, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._memory: dict[str, list[float]] = defaultdict(list)
        self._redis = None
        try:
            import redis

            client = redis.Redis.from_url(get_settings().redis_url, socket_connect_timeout=1)
            client.ping()
            self._redis = client
        except Exception:
            self._redis = None

    def allow(self, key: str) -> tuple[bool, int]:
        now = time.time()
        if self._redis is not None:
            try:
                rkey = f"rl:{key}"
                pipe = self._redis.pipeline()
                pipe.zremrangebyscore(rkey, 0, now - self.window_seconds)
                pipe.zadd(rkey, {str(uuid.uuid4()): now})
                pipe.zcard(rkey)
                pipe.expire(rkey, self.window_seconds)
                _, _, count, _ = pipe.execute()
                remaining = max(0, self.max_requests - int(count))
                return int(count) <= self.max_requests, remaining
            except Exception:
                pass

        bucket = [t for t in self._memory[key] if t > now - self.window_seconds]
        bucket.append(now)
        self._memory[key] = bucket
        remaining = max(0, self.max_requests - len(bucket))
        return len(bucket) <= self.max_requests, remaining


rate_limiter = RateLimiter(
    max_requests=int(os.getenv("GATEWAY_RATE_LIMIT", "120")),
    window_seconds=60,
)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "api-gateway"}


@app.get("/readyz")
def readyz() -> dict:
    return {
        "status": "ready",
        "service": "api-gateway",
        "routes": list(SERVICE_ROUTES.keys()),
    }


@app.get("/v1/gateway/routes")
def list_routes() -> dict:
    return {"routes": SERVICE_ROUTES}


@app.api_route("/api/{service}/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def proxy_request(service: str, path: str, request: Request) -> Response:
    """Authenticate, rate-limit, inject correlation ID, and forward to target service."""
    correlation_id = request.headers.get("X-Correlation-ID") or set_correlation_id()
    client_ip = request.client.host if request.client else "unknown"

    allowed, remaining = rate_limiter.allow(f"{client_ip}:{service}")
    if not allowed:
        return JSONResponse(
            status_code=429,
            content={"error": "rate_limit_exceeded", "detail": "Too many requests"},
            headers={"X-RateLimit-Remaining": "0", "X-Correlation-ID": correlation_id},
        )

    target_base = SERVICE_ROUTES.get(service)
    if not target_base:
        raise HTTPException(status_code=404, detail=f"Unknown service route '{service}'")

    full_req_path = f"/api/{service}/{path}"
    is_public = any(full_req_path.startswith(p) for p in PUBLIC_PREFIXES)
    user_id_header = ""
    if not is_public:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"error": "unauthorized", "detail": "Bearer token required"},
                headers={"X-Correlation-ID": correlation_id},
            )
        try:
            payload = decode_token(auth_header.split(" ", 1)[1], expected_type="access")
            user_id_header = payload.sub
        except ValueError as exc:
            return JSONResponse(
                status_code=401,
                content={"error": "invalid_token", "detail": str(exc)},
                headers={"X-Correlation-ID": correlation_id},
            )

    upstream_url = f"{target_base.rstrip('/')}/{path.lstrip('/')}"
    if request.url.query:
        upstream_url = f"{upstream_url}?{request.url.query}"

    fwd_headers: dict[str, str] = {
        k: v
        for k, v in request.headers.items()
        if k.lower() not in ("host", "content-length")
    }
    fwd_headers["X-Correlation-ID"] = correlation_id
    if user_id_header:
        fwd_headers["X-User-ID"] = user_id_header

    body = await request.body()
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            upstream_resp = await client.request(
                method=request.method,
                url=upstream_url,
                headers=fwd_headers,
                content=body,
            )
    except httpx.RequestError as exc:
        return JSONResponse(
            status_code=502,
            content={"error": "bad_gateway", "detail": f"Upstream '{service}' unavailable: {exc}"},
            headers={"X-Correlation-ID": correlation_id},
        )

    resp_headers = {
        "X-Correlation-ID": correlation_id,
        "X-RateLimit-Remaining": str(remaining),
    }
    return Response(
        content=upstream_resp.content,
        status_code=upstream_resp.status_code,
        headers=resp_headers,
        media_type=upstream_resp.headers.get("content-type", "application/json"),
    )
