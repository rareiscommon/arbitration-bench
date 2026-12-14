"""Parallel critic dispatch and prompt rendering."""

import asyncio
from pathlib import Path

from jinja2.sandbox import SandboxedEnvironment

from src.schemas import CriticReport

_JINJA_ENV = SandboxedEnvironment()


def render_critic_prompt(prompt_path: str | Path, prompt: str, candidate_output: str) -> str:
    """Load and render a critic prompt template with Jinja2."""
    template_text = Path(prompt_path).read_text(encoding="utf-8")
    template = _JINJA_ENV.from_string(template_text)
    return template.render(prompt=prompt, candidate_output=candidate_output)


async def run_single_critic(
    critic_cfg: dict,
    prompt: str,
    candidate_output: str,
    seed: int,
    provider: object,
) -> tuple[CriticReport | None, dict | None]:
    """Execute one critic call, returning (report, None) or (None, failure_dict)."""
    critic_id = critic_cfg["critic_id"]
    model = critic_cfg["model"]
    try:
        rendered = render_critic_prompt(critic_cfg["prompt_path"], prompt, candidate_output)
        report, meta = await provider.acomplete_structured(  # type: ignore[attr-defined]
            model=model,
            prompt=rendered,
            response_model=CriticReport,
            temperature=critic_cfg["temperature"],
            max_tokens=critic_cfg["max_tokens"],
            seed=seed,
            max_retries=critic_cfg["max_retries"],
            timeout_s=critic_cfg["timeout_s"],
        )
        enriched = report.model_copy(
            update={
                "critic_id": critic_id,
                "model_name": model,
                "seed": seed,
                "prompt_variant": critic_cfg["prompt_variant"],
                "token_usage": {
                    "tokens_in": meta.get("tokens_in", 0),
                    "tokens_out": meta.get("tokens_out", 0),
                    "cost_usd": meta.get("cost_usd", 0.0),
                },
                "latency_ms": float(meta.get("latency_ms", 0.0)),
                "raw_response": str(meta.get("raw_response", "")),
            }
        )
        return enriched, None
    except Exception as exc:
        failure = {
            "critic_id": critic_id,
            "model": model,
            "error_type": type(exc).__name__,
            "error": str(exc),
        }
        return None, failure


async def run_critics(
    panel: dict,
    prompt: str,
    candidate_output: str,
    seed: int,
    provider: object,
) -> tuple[list[CriticReport], list[dict]]:
    """Dispatch all panel critics concurrently and collect reports + failures."""
    critics_cfg = panel.get("critics", [])
    results = await asyncio.gather(
        *(
            run_single_critic(cfg, prompt, candidate_output, seed, provider)
            for cfg in critics_cfg
        )
    )

    reports: list[CriticReport] = []
    failures: list[dict] = []
    for report, failure in results:
        if report is not None:
            reports.append(report)
        if failure is not None:
            failures.append(failure)

    return reports, failures
