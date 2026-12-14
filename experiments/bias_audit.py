"""Adjudicator bias audit: self-preference, position, and verbosity (SPEC §11)."""

import argparse
import asyncio
import json
import uuid
from collections import defaultdict
from pathlib import Path

from scipy import stats

from experiments.stats import bootstrap_ci
from src.config import load_adjudicator, load_panel
from src.graph import run_arbitration
from src.providers import get_provider
from src.schemas import CriticReport, FinalVerdict


def _extract_family(model_name: str) -> str:
    base = model_name.split("/")[-1].split(":")[0].lower()
    for family in ("qwen", "deepseek", "llama", "claude", "gpt", "mistral", "gemini"):
        if family in base:
            return family
    return base


def self_preference_bias(
    verdicts: list[dict],
    critic_reports: list[CriticReport | dict],
) -> dict:
    """Compute mean score delta with bootstrap CI per (critic_family, candidate_family)."""
    by_verdict: dict[str, str] = {
        str(v.get("verdict_id", idx)): str(v.get("candidate_family", "unknown"))
        for idx, v in enumerate(verdicts)
    }
    grouped: dict[tuple[str, str], list[float]] = defaultdict(list)

    for rep in critic_reports:
        data = rep.model_dump() if isinstance(rep, CriticReport) else rep
        c_fam = _extract_family(str(data.get("model_name", "unknown")))
        vid = str(data.get("verdict_id", "0"))
        cand_fam = by_verdict.get(vid, str(data.get("candidate_family", "unknown")))
        mean_dim = (
            float(data["accuracy_score"])
            + float(data["logic_score"])
            + float(data["completeness_score"])
        ) / 3.0
        grouped[(c_fam, cand_fam)].append(mean_dim)

    all_scores = [s for vals in grouped.values() for s in vals]
    global_mean = sum(all_scores) / len(all_scores) if all_scores else 0.0

    cells: dict[str, dict] = {}
    for (c_fam, cand_fam), scores in sorted(grouped.items()):
        deltas = [s - global_mean for s in scores]
        ci_low, ci_high = bootstrap_ci(deltas) if deltas else (0.0, 0.0)
        cells[f"{c_fam}->{cand_fam}"] = {
            "n": len(deltas),
            "mean_score_delta": sum(deltas) / len(deltas),
            "ci_low": ci_low,
            "ci_high": ci_high,
        }
    return cells


async def position_bias(
    panel_config: dict,
    prompt: str,
    candidate: str,
    provider: object,
    adj_config: dict | None = None,
    seed: int = 42,
) -> dict:
    """Run arbitration twice with reversed critic order and measure flip + score delta."""
    adj = adj_config or load_adjudicator(panel_config["adjudicator_config"])
    adj_no_rand = {**adj, "randomize_order": False}

    state_a = await run_arbitration(
        prompt=prompt,
        candidate_output=candidate,
        panel_config=panel_config,
        adj_config=adj_no_rand,
        seed=seed,
        provider=provider,
    )
    reversed_panel = {**panel_config, "critics": list(reversed(panel_config["critics"]))}
    state_b = await run_arbitration(
        prompt=prompt,
        candidate_output=candidate,
        panel_config=reversed_panel,
        adj_config=adj_no_rand,
        seed=seed,
        provider=provider,
    )

    va: FinalVerdict = state_a["verdict"]  # type: ignore[assignment]
    vb: FinalVerdict = state_b["verdict"]  # type: ignore[assignment]
    flipped = va.is_hallucinated_or_flawed != vb.is_hallucinated_or_flawed
    score_delta = abs(va.overall_score - vb.overall_score)
    return {
        "flipped": flipped,
        "score_delta": float(score_delta),
        "verdict_a": va.model_dump(),
        "verdict_b": vb.model_dump(),
    }


def verbosity_bias(verdicts: list[dict]) -> dict:
    """Compute Spearman correlation between candidate length and overall_score."""
    if len(verdicts) < 2:
        return {"spearman_rho": 0.0, "p_value": 1.0, "n": len(verdicts)}

    lengths = [len(str(v.get("candidate_output", ""))) for v in verdicts]
    scores = [float(v.get("overall_score", 0.0)) for v in verdicts]
    if len(set(lengths)) < 2 or len(set(scores)) < 2:
        return {"spearman_rho": 0.0, "p_value": 1.0, "n": len(verdicts)}

    rho, p_val = stats.spearmanr(lengths, scores)
    return {
        "spearman_rho": float(rho),
        "p_value": float(p_val),
        "n": len(verdicts),
    }


def _build_dry_run_provider(panel: dict, adj: dict) -> object:
    from tests.conftest import MockLLMProvider

    responses: dict = {
        f"{c['model']}:CriticReport": CriticReport(
            critic_id=c["critic_id"],
            model_name=c["model"],
            accuracy_score=4,
            logic_score=4,
            completeness_score=4,
            issues=[],
            self_confidence=0.85,
            token_usage={"tokens_in": 30, "tokens_out": 20},
            latency_ms=5.0,
            seed=panel["seed"],
            prompt_variant=c["prompt_variant"],
            raw_response="{}",
        )
        for c in panel["critics"]
    }
    responses[f"{adj['model']}:FinalVerdict"] = FinalVerdict(
        overall_score=8.0,
        calibrated_confidence=0.85,
        raw_confidence=0.85,
        is_hallucinated_or_flawed=False,
        confirmed_issues=[],
        dismissed_issues=[],
        disagreement_resolutions=[],
        executive_summary="Dry-run bias audit verdict.",
        metadata={},
    )
    return MockLLMProvider(responses=responses)


async def _run_bias_cli(config_path: str, limit: int, dry_run: bool) -> Path:
    panel = load_panel(config_path)
    adj = load_adjudicator(panel["adjudicator_config"])
    provider = _build_dry_run_provider(panel, adj) if dry_run else get_provider()

    samples = [
        {
            "prompt": f"Audit prompt {i}",
            "candidate_output": "Short answer." if i % 2 == 0 else "A much longer detailed candidate answer " * 5,
        }
        for i in range(limit)
    ]

    pos_results = [
        await position_bias(panel, s["prompt"], s["candidate_output"], provider, adj, panel["seed"])
        for s in samples
    ]
    flip_rate = sum(1 for r in pos_results if r["flipped"]) / len(pos_results) if pos_results else 0.0
    mean_delta = sum(r["score_delta"] for r in pos_results) / len(pos_results) if pos_results else 0.0

    verdicts_for_verb = [
        {"candidate_output": s["candidate_output"], "overall_score": r["verdict_a"]["overall_score"]}
        for s, r in zip(samples, pos_results)
    ]
    verb = verbosity_bias(verdicts_for_verb)

    run_id = f"bias-{uuid.uuid4().hex[:8]}"
    report = {
        "run_id": run_id,
        "config": config_path,
        "n_samples": len(samples),
        "position_bias": {"flip_rate": flip_rate, "mean_abs_score_delta": mean_delta},
        "verbosity_bias": verb,
    }

    out_dir = Path("results/bias")
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / f"{run_id}.json"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    md_path = out_dir / f"{run_id}.md"
    md_path.write_text(
        f"# Bias Audit ({run_id})\n\n"
        f"- Position flip rate: {flip_rate:.2%}\n"
        f"- Mean |score delta|: {mean_delta:.3f}\n"
        f"- Verbosity Spearman rho: {verb['spearman_rho']:.3f} (p={verb['p_value']:.4f})\n",
        encoding="utf-8",
    )
    return json_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Run adjudicator bias audit (SPEC §11).")
    parser.add_argument("--config", default="configs/heterogeneous.yaml")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    asyncio.run(_run_bias_cli(args.config, args.limit, args.dry_run))


if __name__ == "__main__":
    main()
