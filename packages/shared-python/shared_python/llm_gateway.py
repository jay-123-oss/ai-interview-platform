"""Provider-independent LLM Gateway with streaming, routing, budgets, retries, and circuit breaker."""

from __future__ import annotations

import asyncio
import json
import os
import time
from dataclasses import dataclass
from typing import Any, AsyncIterator, Literal, Type

import httpx
from pydantic import BaseModel

from shared_python.logging import get_logger

logger = get_logger("shared_python.llm_gateway")


@dataclass(frozen=True)
class ModelSpec:
    model_id: str
    provider: str
    tier: Literal["fast", "balanced", "reasoning"]
    max_context_tokens: int
    supports_json_schema: bool = True
    supports_tools: bool = True
    cost_per_1k_input: float = 0.0
    cost_per_1k_output: float = 0.0


@dataclass
class LLMResponse:
    content: str
    model_id: str
    provider: str
    provider_mode: Literal["REAL_PROVIDER", "LOCAL_MODEL", "DETERMINISTIC_FALLBACK", "MOCK_PROVIDER"]
    is_production_ai: bool
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_ms: float
    parsed_json: dict[str, Any] | None = None
    fallback_reason: str | None = None


class TokenBudgetExceededError(RuntimeError):
    """Raised when an agent or session exceeds its token or cost budget."""


class CircuitOpenError(RuntimeError):
    """Raised when a provider circuit breaker is open."""


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 5, reset_seconds: float = 30.0) -> None:
        self.failure_threshold = failure_threshold
        self.reset_seconds = reset_seconds
        self._failures = 0
        self._opened_at: float | None = None

    def allow_request(self) -> bool:
        if self._opened_at is None:
            return True
        if time.monotonic() - self._opened_at >= self.reset_seconds:
            self._opened_at = None
            self._failures = 0
            return True
        return False

    def record_success(self) -> None:
        self._failures = 0
        self._opened_at = None

    def record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self.failure_threshold:
            self._opened_at = time.monotonic()


@dataclass
class TokenBudgetTracker:
    max_tokens: int = 100_000
    max_cost_usd: float = 5.0
    used_tokens: int = 0
    used_cost_usd: float = 0.0

    def check_and_record(self, input_tokens: int, output_tokens: int, cost_usd: float) -> None:
        total = input_tokens + output_tokens
        if self.used_tokens + total > self.max_tokens:
            raise TokenBudgetExceededError(
                f"Token budget exceeded: {self.used_tokens + total} > {self.max_tokens}"
            )
        if self.used_cost_usd + cost_usd > self.max_cost_usd:
            raise TokenBudgetExceededError(
                f"Cost budget exceeded: {self.used_cost_usd + cost_usd:.4f} > {self.max_cost_usd}"
            )
        self.used_tokens += total
        self.used_cost_usd += cost_usd


class ModelRegistry:
    def __init__(self) -> None:
        self._models: dict[str, ModelSpec] = {}
        self.register(
            ModelSpec(
                model_id="gpt-4o-mini",
                provider="openai_compatible",
                tier="fast",
                max_context_tokens=128_000,
                cost_per_1k_input=0.00015,
                cost_per_1k_output=0.0006,
            )
        )
        self.register(
            ModelSpec(
                model_id="gpt-4o",
                provider="openai_compatible",
                tier="reasoning",
                max_context_tokens=128_000,
                cost_per_1k_input=0.0025,
                cost_per_1k_output=0.01,
            )
        )
        self.register(
            ModelSpec(
                model_id="mistral-small-latest",
                provider="mistral",
                tier="fast",
                max_context_tokens=32_000,
                cost_per_1k_input=0.0002,
                cost_per_1k_output=0.0006,
            )
        )
        self.register(
            ModelSpec(
                model_id="mistral-large-latest",
                provider="mistral",
                tier="reasoning",
                max_context_tokens=128_000,
                cost_per_1k_input=0.002,
                cost_per_1k_output=0.006,
            )
        )
        self.register(
            ModelSpec(
                model_id="local-deterministic",
                provider="local_fallback",
                tier="fast",
                max_context_tokens=32_000,
                cost_per_1k_input=0.0,
                cost_per_1k_output=0.0,
            )
        )

    def register(self, spec: ModelSpec) -> None:
        self._models[spec.model_id] = spec

    def get(self, model_id: str) -> ModelSpec | None:
        return self._models.get(model_id)

    def select_for_tier(self, tier: Literal["fast", "balanced", "reasoning"]) -> ModelSpec:
        api_key = os.getenv("LLM_API_KEY", "")
        if not api_key:
            return self._models["local-deterministic"]
        preferred_provider = os.getenv("LLM_PROVIDER", "").strip().lower()
        if preferred_provider:
            for spec in self._models.values():
                if spec.provider == preferred_provider and (
                    spec.tier == tier or (tier == "balanced" and spec.tier == "fast")
                ):
                    return spec
            for spec in self._models.values():
                if spec.provider == preferred_provider:
                    return spec
        for spec in self._models.values():
            if spec.tier == tier and spec.provider != "local_fallback":
                return spec
        return self._models["local-deterministic"]


def trim_messages_to_context(
    messages: list[dict[str, str]],
    max_tokens: int,
) -> list[dict[str, str]]:
    """Keep system message + most recent turns within approximate token budget."""
    if not messages:
        return messages
    system_msgs = [m for m in messages if m.get("role") == "system"]
    other_msgs = [m for m in messages if m.get("role") != "system"]
    budget_words = max(200, int(max_tokens * 0.7))
    kept: list[dict[str, str]] = []
    used = sum(len(m.get("content", "").split()) for m in system_msgs)
    for m in reversed(other_msgs):
        w = len(m.get("content", "").split())
        if used + w > budget_words and kept:
            break
        kept.append(m)
        used += w
    return system_msgs + list(reversed(kept))


class LLMGateway:
    """Unified gateway for completions, streaming, structured output, routing, and accounting."""

    def __init__(self, registry: ModelRegistry | None = None) -> None:
        self.registry = registry or ModelRegistry()
        self._breakers: dict[str, CircuitBreaker] = {}

    def health_status(self) -> dict[str, Any]:
        has_key = bool(os.getenv("LLM_API_KEY", ""))
        has_local = bool(os.getenv("LLM_BASE_URL", "")) and not has_key
        mode = "REAL_PROVIDER" if has_key else ("LOCAL_MODEL" if has_local else "DETERMINISTIC_FALLBACK")
        return {
            "provider_mode": mode,
            "provider": os.getenv("LLM_PROVIDER", "local_fallback") if has_key else "local_fallback",
            "degraded": mode == "DETERMINISTIC_FALLBACK",
            "is_production_ai": mode in ("REAL_PROVIDER", "LOCAL_MODEL"),
        }

    def _breaker(self, provider: str) -> CircuitBreaker:
        if provider not in self._breakers:
            self._breakers[provider] = CircuitBreaker()
        return self._breakers[provider]

    async def complete(
        self,
        messages: list[dict[str, str]],
        tier: Literal["fast", "balanced", "reasoning"] = "balanced",
        model_id: str | None = None,
        response_schema: Type[BaseModel] | None = None,
        budget: TokenBudgetTracker | None = None,
        timeout_seconds: float = 30.0,
        temperature: float = 0.2,
        allow_fallback: bool = True,
    ) -> LLMResponse:
        spec = self.registry.get(model_id) if model_id else self.registry.select_for_tier(tier)
        if spec is None:
            spec = self.registry.select_for_tier(tier)

        trimmed = trim_messages_to_context(messages, spec.max_context_tokens)
        breaker = self._breaker(spec.provider)
        start = time.monotonic()

        if spec.provider == "local_fallback" or not os.getenv("LLM_API_KEY", ""):
            resp = self._local_structured_fallback(trimmed, spec, response_schema, start)
        elif not breaker.allow_request():
            if not allow_fallback:
                raise CircuitOpenError(f"Circuit open for provider {spec.provider}")
            resp = self._local_structured_fallback(
                trimmed, spec, response_schema, start, fallback_reason="circuit_open"
            )
        else:
            last_err: Exception | None = None
            resp = None
            for attempt in range(2):
                try:
                    resp = await self._call_openai_compatible(
                        trimmed, spec, response_schema, timeout_seconds, temperature, start
                    )
                    breaker.record_success()
                    break
                except (httpx.HTTPStatusError, httpx.RequestError) as exc:
                    last_err = exc
                    breaker.record_failure()
                    status_code = getattr(getattr(exc, "response", None), "status_code", None)
                    if status_code in (429, 502, 503, 504) and attempt == 0:
                        await asyncio.sleep(0.3)
                        continue
                    break
            if resp is None:
                if not allow_fallback:
                    assert last_err is not None
                    raise last_err
                resp = self._local_structured_fallback(
                    trimmed,
                    spec,
                    response_schema,
                    start,
                    fallback_reason=str(last_err),
                )

        if budget is not None:
            budget.check_and_record(resp.input_tokens, resp.output_tokens, resp.cost_usd)
        return resp

    async def stream(
        self,
        messages: list[dict[str, str]],
        tier: Literal["fast", "balanced", "reasoning"] = "fast",
        timeout_seconds: float = 30.0,
    ) -> AsyncIterator[str]:
        """Yield response text chunks via SSE streaming or chunked fallback."""
        spec = self.registry.select_for_tier(tier)
        trimmed = trim_messages_to_context(messages, spec.max_context_tokens)
        api_key = os.getenv("LLM_API_KEY", "")
        if spec.provider == "local_fallback" or not api_key:
            resp = self._local_structured_fallback(trimmed, spec, None, time.monotonic())
            for word in resp.content.split(" "):
                yield word + " "
            return

        default_base = (
            "https://api.mistral.ai/v1"
            if spec.provider == "mistral"
            else "https://api.openai.com/v1"
        )
        base_url = (os.getenv("LLM_BASE_URL") or default_base).rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                async with client.stream(
                    "POST",
                    f"{base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={"model": spec.model_id, "messages": trimmed, "stream": True},
                ) as r:
                    r.raise_for_status()
                    async for line in r.aiter_lines():
                        if not line.startswith("data: "):
                            continue
                        data_str = line[6:].strip()
                        if data_str == "[DONE]":
                            break
                        chunk = json.loads(data_str)
                        delta = chunk["choices"][0].get("delta", {}).get("content", "")
                        if delta:
                            yield delta
        except Exception:
            resp = self._local_structured_fallback(trimmed, spec, None, time.monotonic(), "stream_error")
            yield resp.content

    async def _call_openai_compatible(
        self,
        messages: list[dict[str, str]],
        spec: ModelSpec,
        response_schema: Type[BaseModel] | None,
        timeout_seconds: float,
        temperature: float,
        start: float,
    ) -> LLMResponse:
        default_base = (
            "https://api.mistral.ai/v1"
            if spec.provider == "mistral"
            else "https://api.openai.com/v1"
        )
        base_url = (os.getenv("LLM_BASE_URL") or default_base).rstrip("/")
        api_key = os.getenv("LLM_API_KEY", "")
        payload: dict[str, Any] = {
            "model": spec.model_id,
            "messages": messages,
            "temperature": temperature,
        }
        if response_schema is not None:
            payload["response_format"] = {"type": "json_object"}

        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            r = await client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json=payload,
            )
            r.raise_for_status()
            data = r.json()

        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        in_tok = int(usage.get("prompt_tokens", 0))
        out_tok = int(usage.get("completion_tokens", 0))
        cost = (in_tok / 1000.0) * spec.cost_per_1k_input + (out_tok / 1000.0) * spec.cost_per_1k_output
        parsed = None
        if response_schema is not None:
            parsed = response_schema.model_validate_json(content).model_dump()
        return LLMResponse(
            content=content,
            model_id=spec.model_id,
            provider=spec.provider,
            provider_mode="REAL_PROVIDER",
            is_production_ai=True,
            input_tokens=in_tok,
            output_tokens=out_tok,
            cost_usd=round(cost, 6),
            latency_ms=round((time.monotonic() - start) * 1000, 2),
            parsed_json=parsed,
        )

    def _local_structured_fallback(
        self,
        messages: list[dict[str, str]],
        spec: ModelSpec,
        response_schema: Type[BaseModel] | None,
        start: float,
        fallback_reason: str | None = None,
    ) -> LLMResponse:
        """Honest non-production fallback when no live LLM key is usable."""
        last_user = next(
            (m["content"] for m in reversed(messages) if m.get("role") == "user"), ""
        )
        in_tok = max(1, sum(len(m.get("content", "").split()) for m in messages))
        if response_schema is not None:
            defaults: dict[str, Any] = {}
            for name, field_info in response_schema.model_fields.items():
                if field_info.default is not None and str(field_info.default) != "PydanticUndefined":
                    defaults[name] = field_info.default
                elif field_info.annotation in (str,):
                    defaults[name] = last_user[:200]
                elif field_info.annotation in (int, float):
                    defaults[name] = 0
                elif field_info.annotation in (bool,):
                    defaults[name] = False
                else:
                    defaults[name] = []
            content = json.dumps(defaults)
            parsed = defaults
        else:
            content = f"[local-fallback] Processed prompt ({len(last_user)} chars)"
            parsed = None
        out_tok = max(1, len(content.split()))
        return LLMResponse(
            content=content,
            model_id=spec.model_id,
            provider="local_fallback",
            provider_mode="DETERMINISTIC_FALLBACK",
            is_production_ai=False,
            input_tokens=in_tok,
            output_tokens=out_tok,
            cost_usd=0.0,
            latency_ms=round((time.monotonic() - start) * 1000, 2),
            parsed_json=parsed,
            fallback_reason=fallback_reason,
        )
