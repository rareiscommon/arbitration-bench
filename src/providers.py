"""Async structured-output LLM provider using instructor + litellm."""

import time
from typing import TypeVar

import instructor
import litellm
from pydantic import BaseModel
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

T = TypeVar("T", bound=BaseModel)

_TRANSIENT_EXCEPTIONS = (
    litellm.RateLimitError,
    TimeoutError,
    ConnectionError,
    litellm.exceptions.Timeout,
    litellm.exceptions.APIConnectionError,
    litellm.exceptions.RateLimitError,
    litellm.exceptions.ServiceUnavailableError,
    litellm.exceptions.InternalServerError,
)


def _extract_usage(completion: object) -> tuple[int, int, str]:
    """Extract (tokens_in, tokens_out, raw_response) from a LiteLLM completion."""
    usage = getattr(completion, "usage", None)
    tokens_in = int(getattr(usage, "prompt_tokens", 0) or 0)
    tokens_out = int(getattr(usage, "completion_tokens", 0) or 0)

    raw_response = ""
    choices = getattr(completion, "choices", None)
    if choices and len(choices) > 0:
        message = getattr(choices[0], "message", None)
        content = getattr(message, "content", None)
        if content is not None:
            raw_response = str(content)
    return tokens_in, tokens_out, raw_response


def _safe_completion_cost(completion: object) -> float:
    """Compute USD cost via litellm, returning 0.0 for local/unlisted models."""
    try:
        return float(litellm.completion_cost(completion_response=completion) or 0.0)
    except Exception:
        return 0.0


async def _rate_limit_aware_sleep(retry_state):
    """On 429, wait longer; otherwise short retry."""
    import litellm
    exc = retry_state.outcome.exception()
    if isinstance(exc, litellm.RateLimitError):
        await asyncio.sleep(15)
    else:
        await asyncio.sleep(2)


async def acomplete_structured(
    model: str,
    prompt: str,
    response_model: type[T],
    temperature: float,
    max_tokens: int,
    seed: int,
    max_retries: int = 2,
    timeout_s: float = 60.0,
) -> tuple[T, dict]:
    """Execute an async structured LLM completion with retries and telemetry."""
    client = instructor.from_litellm(litellm.acompletion, mode=instructor.Mode.JSON)
    start_ns = time.perf_counter_ns()

    validated: T | None = None
    completion: object = None

    async for attempt in AsyncRetrying(
        stop=stop_after_attempt(max(1, max_retries + 1)),
        wait=wait_exponential(multiplier=2, min=2, max=60),
        retry=retry_if_exception_type(_TRANSIENT_EXCEPTIONS),
        reraise=True,
    ):
        with attempt:
            validated, completion = await client.chat.completions.create_with_completion(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                response_model=response_model,
                temperature=temperature,
                max_tokens=max_tokens,
                seed=seed,
                timeout=timeout_s,
                max_retries=max_retries,
            )

    latency_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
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
    """Default async provider delegating to acomplete_structured."""

    async def acomplete_structured(
        self,
        model: str,
        prompt: str,
        response_model: type[T],
        temperature: float,
        max_tokens: int,
        seed: int,
        max_retries: int = 2,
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
    """Return the default LiteLLM-backed structured provider."""
    return LiteLLMProvider()
