"""Async structured-output LLM provider using litellm + Pydantic validation."""

import asyncio
import json
import os
import re
import time
from typing import TypeVar

import litellm
import openai
from pydantic import BaseModel, ValidationError
from tenacity import (
    AsyncRetrying,
    retry_if_exception,
    stop_after_attempt,
)

litellm.suppress_debug_info = True
litellm.drop_params = True

T = TypeVar("T", bound=BaseModel)

_SEMAPHORE = asyncio.Semaphore(int(os.getenv("LLM_MAX_CONCURRENCY", "1")))
_MIN_INTERVAL_S = float(os.getenv("LLM_MIN_INTERVAL_S", "12.0"))
_LAST_CALL_TS = 0.0
_PACE_LOCK = asyncio.Lock()

def _is_retryable(exc: BaseException) -> bool:
    msg = f"{type(exc).__name__}: {exc}".lower()
    if any(k in msg for k in ("ratelimit", "rate limit", "rate_limit", "429", "timeout", "503", "502", "connection", "json", "validation")):
        return True
    return isinstance(
        exc,
        (
            litellm.RateLimitError,
            openai.RateLimitError,
            TimeoutError,
            ConnectionError,
            ValidationError,
            json.JSONDecodeError,
            litellm.exceptions.Timeout,
            litellm.exceptions.APIConnectionError,
            litellm.exceptions.RateLimitError,
            litellm.exceptions.ServiceUnavailableError,
            litellm.exceptions.InternalServerError,
        ),
    )

def _extract_json_object(raw: str) -> str:
    """Strip <think> tags and markdown fences, returning the outermost JSON object."""
    cleaned = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL)
    if fence:
        return fence.group(1)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        return cleaned[start : end + 1]
    return cleaned

def _extract_usage(completion: object) -> tuple[int, int, str]:
    usage = getattr(completion, "usage", None)
    tokens_in = int(getattr(usage, "prompt_tokens", 0) or 0)
    tokens_out = int(getattr(usage, "completion_tokens", 0) or 0)
    raw_response = ""
    choices = getattr(completion, "choices", None)
    if choices and len(choices) > 0:
        message = getattr(choices[0], "message", None)
        content = getattr(message, "content", None)
        if content:
            raw_response = str(content)
        else:
            reasoning = getattr(message, "reasoning_content", None) or getattr(message, "reasoning", None)
            if reasoning:
                raw_response = str(reasoning)
    return tokens_in, tokens_out, raw_response

def _safe_completion_cost(completion: object) -> float:
    try:
        val = litellm.completion_cost(completion_response=completion)
        return float(val) if val is not None else 0.0
    except Exception:
        return 0.0

async def _rate_limit_aware_sleep(retry_state) -> None:
    exc = retry_state.outcome.exception()
    msg = str(exc)
    if any(k in msg.lower() for k in ("ratelimit", "rate limit", "rate_limit", "429")):
        match = re.search(r"try again in ([0-9.]+)s", msg)
        wait_s = (float(match.group(1)) + 3.0) if match else min(65.0, 25.0 * retry_state.attempt_number)
        await asyncio.sleep(wait_s)
    else:
        await asyncio.sleep(min(15.0, 3.0 * retry_state.attempt_number))

async def _pace_request() -> None:
    global _LAST_CALL_TS
    async with _PACE_LOCK:
        now = time.monotonic()
        elapsed = now - _LAST_CALL_TS
        if elapsed < _MIN_INTERVAL_S:
            await asyncio.sleep(_MIN_INTERVAL_S - elapsed)
        _LAST_CALL_TS = time.monotonic()

async def acomplete_structured(
    model: str,
    prompt: str,
    response_model: type[T],
    temperature: float,
    max_tokens: int,
    seed: int,
    max_retries: int = 6,
    timeout_s: float = 60.0,
) -> tuple[T, dict]:
    effective_max_tokens = max(max_tokens, 1600)
    effective_retries = max(max_retries, 6)
    start_ns = time.perf_counter_ns()

    schema_json = json.dumps(response_model.model_json_schema(), indent=2)
    structured_prompt = (
        f"{prompt}\n\n"
        "Respond ONLY with a valid JSON object matching this exact schema (no extra commentary, no null values for numeric fields):\n"
        f"```json\n{schema_json}\n```"
    )

    extra_kwargs: dict = {}
    if "gpt-oss" in model or "qwen3" in model:
        extra_kwargs["reasoning_effort"] = "low"

    validated: T | None = None
    completion: object = None

    async with _SEMAPHORE:
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(effective_retries + 1),
            wait=_rate_limit_aware_sleep,
            retry=retry_if_exception(_is_retryable),
            reraise=True,
        ):
            with attempt:
                await _pace_request()
                completion = await litellm.acompletion(
                    model=model,
                    messages=[{"role": "user", "content": structured_prompt}],
                    temperature=temperature,
                    max_tokens=effective_max_tokens,
                    seed=seed,
                    timeout=timeout_s,
                    num_retries=0,
                    **extra_kwargs,
                )
                _, _, raw_text = _extract_usage(completion)
                json_str = _extract_json_object(raw_text)
                data = json.loads(json_str)
                # Coerce any null numeric fields to safe defaults before Pydantic validation
                for k, v in list(data.items()):
                    if v is None and k in ("self_confidence", "calibrated_confidence", "raw_confidence"):
                        data[k] = 0.5
                    elif v is None and k in ("accuracy_score", "logic_score", "completeness_score"):
                        data[k] = 3
                    elif v is None and k == "overall_score":
                        data[k] = 5.0
                data.setdefault("critic_id", "pending")
                data.setdefault("model_name", model)
                data.setdefault("token_usage", {})
                data.setdefault("latency_ms", 0.0)
                data.setdefault("seed", seed)
                data.setdefault("prompt_variant", "v1")
                data.setdefault("raw_response", "")
                data.setdefault("metadata", {})
                if data.get("issues") is None:
                    data["issues"] = []
                if data.get("confirmed_issues") is None:
                    data["confirmed_issues"] = []
                if data.get("dismissed_issues") is None:
                    data["dismissed_issues"] = []
                if data.get("disagreement_resolutions") is None:
                    data["disagreement_resolutions"] = []
                validated = response_model.model_validate(data)

    latency_ms = float((time.perf_counter_ns() - start_ns) / 1_000_000.0)
    tokens_in, tokens_out, raw_response = _extract_usage(completion)
    if not raw_response and validated is not None:
        raw_response = validated.model_dump_json()

    meta = {
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "latency_ms": latency_ms,
        "cost_usd": _safe_completion_cost(completion),
        "raw_response": raw_response,
        "seed": seed,
        "model": model,
    }
    return validated, meta  # type: ignore[return-value]

class LiteLLMProvider:
    async def acomplete_structured(
        self,
        model: str,
        prompt: str,
        response_model: type[T],
        temperature: float,
        max_tokens: int,
        seed: int,
        max_retries: int = 6,
        timeout_s: float = 60.0,
    ) -> tuple[T, dict]:
        return await acomplete_structured(
            model=model,
            prompt=prompt,
            response_model=response_model,
            temperature=temperature,
            max_tokens=max_tokens,
            seed=seed,
            max_retries=max_retries,
            timeout_s=timeout_s,
        )

def get_provider() -> LiteLLMProvider:
    return LiteLLMProvider()
