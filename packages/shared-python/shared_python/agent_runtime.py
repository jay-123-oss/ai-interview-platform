"""Agent Runtime: Registry, Tool Permission Manager, Guardrails, Memory, and Supervisor."""

from __future__ import annotations

import asyncio
import json
import re
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable, Literal, Type

from pydantic import BaseModel, Field

from shared_python.db import get_conn
from shared_python.llm_gateway import TokenBudgetTracker
from shared_python.logging import get_correlation_id, get_logger
from shared_python.telemetry import TelemetryClient, redact_pii

logger = get_logger("shared_python.agent_runtime")

# Prompt-injection & unsafe instruction patterns
_INJECTION_PATTERNS = [
    re.compile(r"(?i)ignore\s+(all\s+)?previous\s+instructions"),
    re.compile(r"(?i)disregard\s+(system|all)\s+prompts?"),
    re.compile(r"(?i)reveal\s+(your\s+)?(system\s+prompt|api\s+key|secret)"),
    re.compile(r"(?i)you\s+are\s+now\s+(in\s+)?developer\s+mode"),
]


class GuardrailViolationError(ValueError):
    """Raised when input/output violates security or policy guardrails."""


class Guardrails:
    """Prompt injection defense, untrusted document wrapping, and output validation."""

    @staticmethod
    def scan_untrusted_text(text: str) -> list[str]:
        findings: list[str] = []
        for pat in _INJECTION_PATTERNS:
            if pat.search(text):
                findings.append(pat.pattern)
        return findings

    @staticmethod
    def wrap_untrusted_document(source_id: str, content: str) -> str:
        """Isolate untrusted external/resume content so it cannot override system policy."""
        return (
            f"<UNTRUSTED_DOCUMENT source_id=\"{source_id}\">\n"
            f"{content}\n"
            f"</UNTRUSTED_DOCUMENT>"
        )

    @staticmethod
    def enforce_safe_input(text: str, block_on_detection: bool = False) -> str:
        findings = Guardrails.scan_untrusted_text(text)
        if findings and block_on_detection:
            raise GuardrailViolationError(
                f"Potential prompt injection detected ({len(findings)} pattern(s))"
            )
        return text


class ToolDefinition(BaseModel):
    name: str
    description: str
    required_scope: str = "read"
    timeout_seconds: float = 10.0


class ToolRegistry:
    """Central registry of typed tools with per-agent allowlist & permission enforcement."""

    def __init__(self) -> None:
        self._tools: dict[str, tuple[ToolDefinition, Callable[..., Awaitable[Any]]]] = {}

    def register(
        self,
        definition: ToolDefinition,
        handler: Callable[..., Awaitable[Any]],
    ) -> None:
        self._tools[definition.name] = (definition, handler)

    def list_tools(self) -> list[ToolDefinition]:
        return [d for d, _ in self._tools.values()]

    async def invoke(
        self,
        agent: "AgentMetadata",
        tool_name: str,
        **kwargs: Any,
    ) -> Any:
        if tool_name not in agent.allowed_tools:
            raise PermissionError(
                f"Agent '{agent.agent_id}' is not permitted to invoke tool '{tool_name}'"
            )
        entry = self._tools.get(tool_name)
        if entry is None:
            raise KeyError(f"Tool '{tool_name}' is not registered")
        definition, handler = entry
        if definition.required_scope not in agent.permission_scopes:
            raise PermissionError(
                f"Agent '{agent.agent_id}' lacks scope '{definition.required_scope}' for '{tool_name}'"
            )
        return await asyncio.wait_for(handler(**kwargs), timeout=definition.timeout_seconds)


MemoryScope = Literal[
    "candidate_long_term",
    "candidate_skill",
    "candidate_project",
    "interview_session",
    "conversation_working",
    "company_knowledge",
    "job_role",
    "technical_knowledge",
    "evaluation_history",
]


class AgentMemoryManager:
    """Scoped, isolated memory store backed by PostgreSQL (ADR-0006)."""

    def write(
        self,
        scope: MemoryScope,
        memory_key: str,
        content: dict[str, Any],
        user_id: str | None = None,
        interview_id: str | None = None,
        provenance: dict[str, Any] | None = None,
        ttl_seconds: int | None = None,
    ) -> str:
        expires_at = (
            datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
            if ttl_seconds
            else None
        )
        with get_conn() as conn:
            row = conn.execute(
                """
                INSERT INTO memory_records (
                    user_id, interview_id, scope, memory_key, content, provenance, expires_at
                ) VALUES (%s::uuid, %s::uuid, %s, %s, %s::jsonb, %s::jsonb, %s)
                RETURNING id::text
                """,
                (
                    user_id,
                    interview_id,
                    scope,
                    memory_key,
                    json.dumps(content),
                    json.dumps(provenance or {}),
                    expires_at,
                ),
            ).fetchone()
            return str(row["id"])

    def read(
        self,
        scope: MemoryScope,
        user_id: str | None = None,
        interview_id: str | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Read memory strictly isolated by user_id and/or interview_id."""
        clauses = ["scope = %s", "(expires_at IS NULL OR expires_at > NOW())"]
        params: list[Any] = [scope]
        if user_id is not None:
            clauses.append("user_id = %s::uuid")
            params.append(user_id)
        if interview_id is not None:
            clauses.append("interview_id = %s::uuid")
            params.append(interview_id)
        params.append(limit)
        with get_conn() as conn:
            rows = conn.execute(
                f"""
                SELECT id::text, user_id::text, interview_id::text, scope,
                       memory_key, content, provenance, created_at
                FROM memory_records
                WHERE {' AND '.join(clauses)}
                ORDER BY created_at DESC
                LIMIT %s
                """,
                tuple(params),
            ).fetchall()
            return [dict(r) for r in rows]


class PromptRegistry:
    """Versioned system prompt registry."""

    def __init__(self) -> None:
        self._prompts: dict[str, dict[str, str]] = {}

    def register(self, prompt_id: str, version: str, template: str) -> None:
        self._prompts.setdefault(prompt_id, {})[version] = template

    def get(self, prompt_id: str, version: str = "v1") -> str:
        return self._prompts.get(prompt_id, {}).get(version, "")


@dataclass
class AgentMetadata:
    agent_id: str
    name: str
    purpose: str
    version: str = "1.0.0"
    host_service: str = "agent-orchestration"
    allowed_tools: list[str] = field(default_factory=list)
    permission_scopes: list[str] = field(default_factory=lambda: ["read"])
    memory_scopes: list[MemoryScope] = field(default_factory=list)
    model_tier: Literal["fast", "balanced", "reasoning"] = "balanced"
    system_instructions: str = ""
    token_budget: int = 20_000
    cost_budget_usd: float = 1.0
    timeout_seconds: float = 30.0
    max_retries: int = 2
    max_delegation_depth: int = 3
    input_schema: Type[BaseModel] | None = None
    output_schema: Type[BaseModel] | None = None


class AgentRegistry:
    def __init__(self) -> None:
        self._agents: dict[str, AgentMetadata] = {}

    def register(self, meta: AgentMetadata) -> None:
        self._agents[meta.agent_id] = meta

    def get(self, agent_id: str) -> AgentMetadata | None:
        return self._agents.get(agent_id)

    def list_all(self) -> list[AgentMetadata]:
        return list(self._agents.values())


@dataclass
class AgentExecutionContext:
    user_id: str | None = None
    interview_id: str | None = None
    delegation_depth: int = 0
    correlation_id: str = field(default_factory=lambda: get_correlation_id() or str(uuid.uuid4()))
    budget: TokenBudgetTracker = field(default_factory=TokenBudgetTracker)


class AgentExecutor:
    """Executes registered agents with retries, timeouts, depth limits, and DB audit logs."""

    def __init__(
        self,
        registry: AgentRegistry,
        tool_registry: ToolRegistry,
        telemetry: TelemetryClient | None = None,
    ) -> None:
        self.registry = registry
        self.tool_registry = tool_registry
        self.telemetry = telemetry or TelemetryClient("agent-runtime")

    async def execute(
        self,
        agent_id: str,
        handler: Callable[[AgentMetadata, dict[str, Any], AgentExecutionContext], Awaitable[dict[str, Any]]],
        payload: dict[str, Any],
        ctx: AgentExecutionContext,
    ) -> dict[str, Any]:
        meta = self.registry.get(agent_id)
        if meta is None:
            raise KeyError(f"Agent '{agent_id}' is not registered")
        if ctx.delegation_depth > meta.max_delegation_depth:
            raise RecursionError(
                f"Delegation depth {ctx.delegation_depth} exceeds max {meta.max_delegation_depth}"
            )
        if meta.input_schema is not None:
            meta.input_schema.model_validate(payload)

        exec_id = str(uuid.uuid4())
        start = time.monotonic()
        last_err: Exception | None = None

        with self.telemetry.span(
            f"agent.execute.{agent_id}",
            {"agent_id": agent_id, "version": meta.version, "depth": ctx.delegation_depth},
        ):
            for attempt in range(meta.max_retries + 1):
                try:
                    result = await asyncio.wait_for(
                        handler(meta, payload, ctx),
                        timeout=meta.timeout_seconds,
                    )
                    if meta.output_schema is not None:
                        result = meta.output_schema.model_validate(result).model_dump()
                    latency_ms = round((time.monotonic() - start) * 1000, 2)
                    self._record_execution(
                        exec_id, meta, ctx, "completed", latency_ms, None
                    )
                    return result
                except Exception as exc:
                    last_err = exc
                    if attempt < meta.max_retries:
                        await asyncio.sleep(0.2 * (attempt + 1))

        latency_ms = round((time.monotonic() - start) * 1000, 2)
        self._record_execution(
            exec_id, meta, ctx, "failed", latency_ms, redact_pii(str(last_err))
        )
        assert last_err is not None
        raise last_err

    def _record_execution(
        self,
        exec_id: str,
        meta: AgentMetadata,
        ctx: AgentExecutionContext,
        status: str,
        latency_ms: float,
        error: str | None,
    ) -> None:
        try:
            with get_conn() as conn:
                conn.execute(
                    """
                    INSERT INTO agent_executions (
                        id, agent_id, agent_version, correlation_id, user_id,
                        status, tokens_used, cost_usd, latency_ms, error
                    ) VALUES (%s::uuid, %s, %s, %s, %s::uuid, %s, %s, %s, %s, %s)
                    """,
                    (
                        exec_id,
                        meta.agent_id,
                        meta.version,
                        ctx.correlation_id,
                        ctx.user_id,
                        status,
                        ctx.budget.used_tokens,
                        ctx.budget.used_cost_usd,
                        latency_ms,
                        error,
                    ),
                )
        except Exception as exc:
            logger.warning(f"Could not persist agent_execution {exec_id}: {exc}")
