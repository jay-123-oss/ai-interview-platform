"""Typed NATS / JetStream event envelope and async client helper."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field

from shared_python.logging import get_correlation_id, get_logger

logger = get_logger("shared_python.messaging")


class RetryPolicy(BaseModel):
    max_attempts: int = 3
    backoff_seconds: float = 1.0


class EventEnvelope(BaseModel):
    """Standard NATS/JetStream message envelope per ADR-0003."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    correlation_id: str = Field(default_factory=lambda: get_correlation_id() or str(uuid.uuid4()))
    schema_version: str = "1.0"
    event_type: str
    source_service: str
    idempotency_key: str = Field(default_factory=lambda: str(uuid.uuid4()))
    retry_policy: RetryPolicy = Field(default_factory=RetryPolicy)
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    payload: dict[str, Any] = Field(default_factory=dict)

    def to_bytes(self) -> bytes:
        return self.model_dump_json().encode("utf-8")

    @classmethod
    def from_bytes(cls, raw: bytes) -> "EventEnvelope":
        return cls.model_validate_json(raw.decode("utf-8"))


class NatsBus:
    """Lightweight async NATS + JetStream publisher/requester with graceful fallback."""

    def __init__(self, nats_url: str) -> None:
        self.nats_url = nats_url
        self._nc = None
        self._js = None

    async def connect(self) -> bool:
        try:
            import nats

            self._nc = await nats.connect(self.nats_url, connect_timeout=2)
            self._js = self._nc.jetstream()
            return True
        except Exception as exc:
            logger.warning(f"NATS connection unavailable ({self.nats_url}): {exc}")
            self._nc = None
            self._js = None
            return False

    async def publish_event(self, subject: str, envelope: EventEnvelope) -> bool:
        if self._nc is None:
            return False
        try:
            await self._nc.publish(subject, envelope.to_bytes())
            return True
        except Exception as exc:
            logger.error(f"Failed to publish to {subject}: {exc}")
            return False

    async def request_json(
        self, subject: str, payload: dict[str, Any], timeout: float = 5.0
    ) -> dict[str, Any] | None:
        if self._nc is None:
            return None
        try:
            msg = await self._nc.request(
                subject, json.dumps(payload).encode("utf-8"), timeout=timeout
            )
            return json.loads(msg.data.decode("utf-8"))
        except Exception as exc:
            logger.error(f"NATS request to {subject} failed: {exc}")
            return None

    async def close(self) -> None:
        if self._nc is not None:
            await self._nc.close()
            self._nc = None
            self._js = None
