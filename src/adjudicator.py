"""De-biased adjudicator that anonymizes, randomizes, and resolves disagreements."""

import json
import random
from pathlib import Path

from jinja2.sandbox import SandboxedEnvironment

from src.schemas import CriticReport, Disagreement, FinalVerdict

_JINJA_ENV = SandboxedEnvironment()


def _anonymized_label(index: int) -> str:
    if index < 26:
        return f"Critic_{chr(ord('A') + index)}"
    return f"Critic_{index + 1}"


def _prepare_critic_payload(
    reports: list[CriticReport],
    anonymize: bool,
    randomize_order: bool,
    seed: int,
) -> tuple[list[dict], list[str]]:
    ordered = list(reports)
    if randomize_order:
        random.Random(seed).shuffle(ordered)

    serialized: list[dict] = []
    order_mapping: list[str] = []
    for idx, report in enumerate(ordered):
        order_mapping.append(report.critic_id)
        data = report.model_dump(
            exclude={"token_usage", "latency_ms", "raw_response", "seed", "prompt_variant"}
        )
        if anonymize:
            data["critic_id"] = _anonymized_label(idx)
            data["model_name"] = "anonymized"
        serialized.append(data)
    return serialized, order_mapping


def _fallback_verdict(reports, disagreements, error_note: str):
    """Deterministic fallback when LLM adjudicator fails on JSON."""
    from src.schemas import FinalVerdict
    if not reports:
        return FinalVerdict(
            overall_score=1.0,
            calibrated_confidence=0.0,
            raw_confidence=0.0,
            is_hallucinated_or_flawed=True,
            confirmed_issues=[],
            dismissed_issues=[],
            disagreement_resolutions=[],
            executive_summary=f"All critics failed. {error_note}",
            metadata={"fallback": True, "error": error_note},
        )
    # Merge all issues from all critics, dedupe by quote
    seen = set()
    merged = []
    for r in reports:
        for issue in r.issues:
            key = (issue.quote, issue.suggested_failure_type)
            if key not in seen:
                seen.add(key)
                merged.append(issue)
    # Overall score from mean dimension scores, mapped 1-5 → 1-10
    dims = []
    for r in reports:
        dims.extend([r.accuracy_score, r.logic_score, r.completeness_score])
    mean_dim = sum(dims) / len(dims) if dims else 1.0
    overall = max(1.0, min(10.0, mean_dim * 2.0))
    flawed = any(i.severity >= 3 for i in merged) or overall < 6.5
    confs = [r.self_confidence for r in reports]
    raw_conf = sum(confs) / len(confs) if confs else 0.5
    return FinalVerdict(
        overall_score=round(overall, 2),
        calibrated_confidence=round(raw_conf, 2),
        raw_confidence=round(raw_conf, 2),
        is_hallucinated_or_flawed=flawed,
        confirmed_issues=merged,
        dismissed_issues=[],
        disagreement_resolutions=[
            {"dimension": d.dimension, "resolution": f"Auto-resolved: {d.disagreement_type}"}
            for d in disagreements
        ],
        executive_summary=f"Deterministic synthesis (LLM adjudicator failed on JSON validation). {len(merged)} issue(s) from {len(reports)} critic(s). Error: {error_note[:120]}",
        metadata={"fallback": True, "error": error_note[:200]},
    )



async def adjudicate(
    prompt: str,
    candidate_output: str,
    reports: list[CriticReport],
    disagreements: list[Disagreement],
    adj_config: dict,
    provider: object,
    seed: int | None = None,
) -> FinalVerdict:
    """Run the adjudicator over anonymized, order-randomized critic reports."""
    effective_seed = seed if seed is not None else (reports[0].seed if reports else 42)
    anonymize = bool(adj_config.get("anonymize_critics", True))
    randomize = bool(adj_config.get("randomize_order", True))

    serialized_reports, order_mapping = _prepare_critic_payload(
        reports=reports,
        anonymize=anonymize,
        randomize_order=randomize,
        seed=effective_seed,
    )
    serialized_disagreements = [d.model_dump() for d in disagreements]

    template_text = Path(adj_config["prompt_path"]).read_text(encoding="utf-8")
    rendered = _JINJA_ENV.from_string(template_text).render(
        prompt=prompt,
        candidate_output=candidate_output,
        critic_reports=json.dumps(serialized_reports, indent=2),
        disagreements=json.dumps(serialized_disagreements, indent=2),
    )

    try:
        verdict, meta = await provider.acomplete_structured(  # type: ignore[attr-defined]
            model=adj_config["model"],
            prompt=rendered,
            response_model=FinalVerdict,
            temperature=adj_config["temperature"],
            max_tokens=adj_config["max_tokens"],
            seed=effective_seed,
            max_retries=adj_config["max_retries"],
            timeout_s=adj_config["timeout_s"],
        )
    except Exception as exc:
        return _fallback_verdict(reports, disagreements, str(exc))

    merged_meta = {
        **verdict.metadata,
        "adjudicator_model": adj_config["model"],
        "anonymized": anonymize,
        "randomized": randomize,
        "critic_order": order_mapping,
        "tokens_in": meta.get("tokens_in", 0),
        "tokens_out": meta.get("tokens_out", 0),
        "latency_ms": meta.get("latency_ms", 0.0),
        "cost_usd": meta.get("cost_usd", 0.0),
    }
    return verdict.model_copy(update={"metadata": merged_meta})
