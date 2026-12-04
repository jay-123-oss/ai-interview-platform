"""Observability adapter (OpenTelemetry + optional Langfuse) with PII redaction."""

from __future__ import annotations

import os
import re
from contextlib import contextmanager
from typing import Any, Iterator

from opentelemetry import trace

from shared_python.logging import get_correlation_id, get_logger

logger = get_logger("shared_python.telemetry")

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE_RE = re.compile(r"\+?\d[\d\s\-()]{7,15}\d")
_SECRET_RE = re.compile(r"(?i)(bearer\s+[a-z0-9\-_.]+|sk-[a-z0-9]{12,}|password[\"']?\s*[:=]\s*[\"'][^\"']+)")


def redact_pii(text: str) -> str:
    """Redact emails, phone numbers, and tokens before sending to telemetry."""
    if not text:
        return text
    out = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    out = _PHONE_RE.sub("[REDACTED_PHONE]", out)
    out = _SECRET_RE.sub("[REDACTED_SECRET]", out)
    return out


class TelemetryClient:
    """Unified tracing client with OTel spans and optional Langfuse export."""

    def __init__(self, service_name: str) -> None:
        self.service_name = service_name
        self._tracer = trace.get_tracer(service_name)
        self._langfuse = None
        if os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"):
            try:
                from langfuse import Langfuse

                self._langfuse = Langfuse()
            except Exception as exc:
                logger.warning(f"Langfuse init skipped: {exc}")

    @contextmanager
    def span(self, name: str, attributes: dict[str, Any] | None = None) -> Iterator[Any]:
        safe_attrs = {
            k: redact_pii(str(v)) if isinstance(v, str) else v
            for k, v in (attributes or {}).items()
        }
        safe_attrs["correlation_id"] = get_correlation_id() or ""
        with self._tracer.start_as_current_span(name, attributes=safe_attrs) as sp:
            yield sp
