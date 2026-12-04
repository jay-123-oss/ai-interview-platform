"""Standardized API error models."""

from __future__ import annotations

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    error: str
    detail: str
    correlation_id: str | None = None
    schema_version: str = "1.0"
