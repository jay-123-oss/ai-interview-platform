"""Centralized environment-driven configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


def _load_dotenv_if_present() -> None:
    """Load root .env into os.environ without overwriting existing env vars."""
    cur = Path(__file__).resolve()
    for parent in cur.parents:
        env_file = parent / ".env"
        if env_file.is_file():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
            break


_load_dotenv_if_present()


@dataclass(frozen=True)
class Settings:
    env: str
    log_level: str
    database_url: str
    redis_url: str
    nats_url: str
    qdrant_url: str
    jwt_secret: str
    jwt_algorithm: str
    access_token_expires_minutes: int
    refresh_token_expires_days: int
    llm_provider: str
    llm_api_key: str
    llm_base_url: str


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load settings from environment variables. Cached per process."""
    return Settings(
        env=os.getenv("ENV", "dev"),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        database_url=os.getenv(
            "DATABASE_URL",
            "postgresql://interview_user:interview_pass@localhost:5433/interview_db",
        ),
        redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        nats_url=os.getenv("NATS_URL", "nats://localhost:4222"),
        qdrant_url=os.getenv("QDRANT_URL", "http://localhost:6333"),
        jwt_secret=os.getenv("JWT_SECRET", "dev-insecure-secret-change-in-prod-32bytes!"),
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
        access_token_expires_minutes=int(os.getenv("ACCESS_TOKEN_EXPIRES_MINUTES", "15")),
        refresh_token_expires_days=int(os.getenv("REFRESH_TOKEN_EXPIRES_DAYS", "30")),
        llm_provider=os.getenv("LLM_PROVIDER", "openai_compatible"),
        llm_api_key=os.getenv("LLM_API_KEY", ""),
        llm_base_url=os.getenv("LLM_BASE_URL", ""),
    )
