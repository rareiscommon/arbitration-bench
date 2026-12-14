"""Confidence-gated cost-aware routing (SPEC §16)."""

import uuid
from pathlib import Path

from src.calibration import calibrate
from src.config import load_adjudicator, load_panel
from src.critics import run_single_critic
from src.graph import run_arbitration
from src.schemas import FinalVerdict
from src.storage import VerdictStore


async def route_and_arbitrate(
    prompt: str,
    candidate_output: str,
    panel_config_path: str | Path,
    adj_config_path: str | Path,
    provider: object,
    store: VerdictStore,
    seed: int = 42,
    threshold: float = 0.85,
    run_id: str | None = None,
) -> dict:
    """Run Stage-1 single critic; fast-path if self_confidence >= threshold, else escalate."""
    panel = load_panel(panel_config_path)
    adj = load_adjudicator(adj_config_path)
    effective_run_id = run_id or f"gated-{uuid.uuid4().hex[:12]}"

    first_critic = panel["critics"][0]
    report, failure = await run_single_critic(
        critic_cfg=first_critic,
        prompt=prompt,
        candidate_output=candidate_output,
        seed=seed,
        provider=provider,
    )

    if report is not None and report.self_confidence >= threshold:
        mean_dim = (
            report.accuracy_score + report.logic_score + report.completeness_score
        ) / 3.0
        overall_score = min(10.0, max(1.0, mean_dim * 2.0))
        flawed = (
            min(report.accuracy_score, report.logic_score, report.completeness_score) <= 3
            or any(iss.severity >= 3 for iss in report.issues)
        )
        cal_conf = calibrate(report.self_confidence)
        verdict = FinalVerdict(
            overall_score=overall_score,
            calibrated_confidence=cal_conf,
            raw_confidence=report.self_confidence,
            is_hallucinated_or_flawed=flawed,
            confirmed_issues=list(report.issues) if flawed else [],
            dismissed_issues=[],
            disagreement_resolutions=[],
            executive_summary=(
                f"Gated fast-path verdict from {report.critic_id} "
                f"(confidence={report.self_confidence:.2f} >= {threshold:.2f})."
            ),
            metadata={
                "routing_path": "gated_fast",
                "threshold": threshold,
                "tokens_in": report.token_usage.get("tokens_in", 0),
                "tokens_out": report.token_usage.get("tokens_out", 0),
                "latency_ms": report.latency_ms,
                "cost_usd": report.token_usage.get("cost_usd", 0.0),
            },
        )
        verdict_id = store.save_verdict(
            run_id=effective_run_id,
            panel_config_name=panel["name"],
            sample_id=None,
            prompt=prompt,
            candidate_output=candidate_output,
            verdict=verdict,
            critic_reports=[report],
            critic_failures=[],
            disagreements=[],
            routing_path="gated_fast",
            metadata={"seed": seed, "threshold": threshold},
        )
        return {
            "verdict_id": verdict_id,
            "verdict": verdict,
            "trace_id": effective_run_id,
            "routing_path": "gated_fast",
            "latency_ms": float(report.latency_ms),
            "cost_usd": float(report.token_usage.get("cost_usd", 0.0)),
        }

    state = await run_arbitration(
        prompt=prompt,
        candidate_output=candidate_output,
        panel_config=panel,
        adj_config=adj,
        seed=seed,
        provider=provider,
    )
    verdict = state["verdict"]
    assert verdict is not None
    verdict = verdict.model_copy(
        update={
            "metadata": {
                **verdict.metadata,
                "routing_path": "gated_escalated",
                "threshold": threshold,
                "stage1_failure": failure,
            }
        }
    )
    reports = state.get("critic_reports", [])
    total_latency = sum(float(r.latency_ms) for r in reports) + float(
        verdict.metadata.get("latency_ms", 0.0)
    )
    total_cost = sum(float(r.token_usage.get("cost_usd", 0.0)) for r in reports) + float(
        verdict.metadata.get("cost_usd", 0.0)
    )

    verdict_id = store.save_verdict(
        run_id=effective_run_id,
        panel_config_name=panel["name"],
        sample_id=None,
        prompt=prompt,
        candidate_output=candidate_output,
        verdict=verdict,
        critic_reports=reports,
        critic_failures=state.get("critic_failures", []),
        disagreements=state.get("disagreements", []),
        routing_path="gated_escalated",
        metadata={"seed": seed, "threshold": threshold},
    )
    return {
        "verdict_id": verdict_id,
        "verdict": verdict,
        "trace_id": effective_run_id,
        "routing_path": "gated_escalated",
        "latency_ms": total_latency,
        "cost_usd": total_cost,
    }


async def sweep_thresholds(
    prompt: str,
    candidate_output: str,
    panel_config_path: str | Path,
    adj_config_path: str | Path,
    provider: object,
    store: VerdictStore,
    thresholds: list[float],
    seed: int = 42,
) -> list[dict]:
    """Sweep confidence thresholds and return per-threshold routing, score, latency, and cost."""
    results: list[dict] = []
    for tau in thresholds:
        res = await route_and_arbitrate(
            prompt=prompt,
            candidate_output=candidate_output,
            panel_config_path=panel_config_path,
            adj_config_path=adj_config_path,
            provider=provider,
            store=store,
            seed=seed,
            threshold=tau,
        )
        results.append(
            {
                "threshold": tau,
                "routing_path": res["routing_path"],
                "overall_score": res["verdict"].overall_score,
                "latency_ms": res["latency_ms"],
                "cost_usd": res["cost_usd"],
            }
        )
    return results
