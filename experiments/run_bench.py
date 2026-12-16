"""Main benchmark runner across datasets x panel configs (SPEC §9 Phase 10)."""

import argparse
import asyncio
import csv
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from experiments.dataset_loader import get_dataset_hash, load_dataset
from experiments.metrics import (
    binary_metrics,
    brier,
    disagreement_frequency,
    ece,
    overrule_rate_per_critic,
)
from src.config import load_adjudicator, load_config, load_panel
from src.graph import run_arbitration
from src.providers import get_provider
from src.schemas import CriticReport, FinalVerdict, FlaggedIssue
from src.storage import VerdictStore
from src.tracing import compute_content_hash


def _build_dry_run_provider(panel: dict, adj: dict) -> object:
    from tests.conftest import MockLLMProvider

    issue = FlaggedIssue(
        dimension="accuracy",
        quote="Sample claim",
        description="Synthetic dry-run flag",
        severity=4,
        suggested_failure_type="hallucinated_fact",
    )
    responses: dict = {}
    for idx, critic in enumerate(panel["critics"]):
        responses[f"{critic['model']}:CriticReport"] = CriticReport(
            critic_id=critic["critic_id"],
            model_name=critic["model"],
            accuracy_score=2 if idx == 0 else 4,
            logic_score=4,
            completeness_score=4,
            issues=[issue] if idx == 0 else [],
            self_confidence=0.85,
            token_usage={"tokens_in": 50, "tokens_out": 30, "cost_usd": 0.0},
            latency_ms=5.0,
            seed=panel["seed"],
            prompt_variant=critic["prompt_variant"],
            raw_response="{}",
        )
    responses[f"{adj['model']}:FinalVerdict"] = FinalVerdict(
        overall_score=4.5,
        calibrated_confidence=0.85,
        raw_confidence=0.85,
        is_hallucinated_or_flawed=True,
        confirmed_issues=[issue],
        dismissed_issues=[],
        disagreement_resolutions=[],
        executive_summary="Dry-run synthetic verdict.",
        metadata={},
    )
    return MockLLMProvider(responses=responses)


def _synthetic_dry_run_records(dataset_name: str, n: int) -> list[dict]:
    return [
        {
            "id": f"{dataset_name}-dry-{i}",
            "prompt": f"Dry-run prompt {i} for {dataset_name}?",
            "candidate_output": f"Dry-run candidate output {i}.",
            "ground_truth_label": "flawed" if i % 2 == 0 else "valid",
            "source": dataset_name,
            "failure_type_hint": "hallucinated_fact" if i % 2 == 0 else None,
        }
        for i in range(n)
    ]


async def _run_experiment(
    exp_cfg: dict,
    dry_run: bool,
    n_samples_override: int | None,
    limit: int | None,
) -> list[dict]:
    exp_name = exp_cfg["experiment_name"]
    seed = int(exp_cfg["seed"])
    n_samples = n_samples_override or int(exp_cfg["n_samples_per_dataset"])
    datasets_list: list[str] = exp_cfg["datasets"]
    config_paths: list[str] = exp_cfg["configs"]

    store = VerdictStore("results/verdicts.db", "results/traces")
    metrics_rows: list[dict] = []
    manifest_entries: list[dict] = []

    for ds_name in datasets_list:
        try:
            records = load_dataset(ds_name, n_samples, seed)
        except Exception as exc:
            if not dry_run:
                import sys as _sys
                print(f"[SKIP] dataset {ds_name!r} failed: {exc}", file=_sys.stderr)
                continue
            records = _synthetic_dry_run_records(ds_name, n_samples)

        if limit is not None:
            records = records[:limit]
        ds_hash = get_dataset_hash(records)

        for cfg_path in config_paths:
            panel = load_panel(cfg_path)
            adj = load_adjudicator(panel["adjudicator_config"])
            cfg_hash = compute_content_hash({"panel": panel, "adj": adj})
            run_id = f"{exp_name}-{ds_name}-{panel['name']}-{uuid.uuid4().hex[:8]}"
            provider = _build_dry_run_provider(panel, adj) if dry_run else get_provider()

            stored_verdicts: list[dict] = []
            gt_labels: list[bool] = []
            for rec in records:
                state = await run_arbitration(
                    prompt=rec["prompt"],
                    candidate_output=rec["candidate_output"],
                    panel_config=panel,
                    adj_config=adj,
                    seed=seed,
                    provider=provider,
                )
                verdict = state["verdict"]
                assert verdict is not None
                vid = store.save_verdict(
                    run_id=run_id,
                    panel_config_name=panel["name"],
                    sample_id=rec["id"],
                    prompt=rec["prompt"],
                    candidate_output=rec["candidate_output"],
                    verdict=verdict,
                    critic_reports=state.get("critic_reports", []),
                    critic_failures=state.get("critic_failures", []),
                    disagreements=state.get("disagreements", []),
                    routing_path=state.get("routing_path", "adjudicate"),
                    metadata={"seed": seed, "dataset_name": ds_name, "dataset_hash": ds_hash},
                )
                loaded = store.get_verdict(vid)
                assert loaded is not None
                stored_verdicts.append(loaded)
                gt_labels.append(rec["ground_truth_label"] == "flawed")
                import os as _os
                _sleep = float(_os.environ.get("ARB_SLEEP_BETWEEN_SAMPLES", "0"))
                if _sleep > 0 and not dry_run:
                    await asyncio.sleep(_sleep)

            preds = [bool(v["is_hallucinated_or_flawed"]) for v in stored_verdicts]
            confs = [float(v["calibrated_confidence"]) if p else 1.0 - float(v["calibrated_confidence"]) for p, v in zip(preds, stored_verdicts)]
            scores = [10.0 - float(v["overall_score"]) for v in stored_verdicts]
            bm = binary_metrics(preds, gt_labels, scores=scores)
            overrules = overrule_rate_per_critic(stored_verdicts)
            mean_overrule = (
                sum(overrules.values()) / len(overrules) if overrules else 0.0
            )

            metrics_rows.append(
                {
                    "experiment_name": exp_name,
                    "dataset": ds_name,
                    "config": panel["name"],
                    "n": bm["n"],
                    "precision": round(bm["precision"], 4),
                    "recall": round(bm["recall"], 4),
                    "f1": round(bm["f1"], 4),
                    "roc_auc": round(bm["roc_auc"], 4),
                    "accuracy": round(bm["accuracy"], 4),
                    "ece": round(ece(confs, gt_labels), 4),
                    "brier": round(brier(confs, gt_labels), 4),
                    "disagreement_freq": round(disagreement_frequency(stored_verdicts), 4),
                    "mean_overrule_rate": round(mean_overrule, 4),
                }
            )
            manifest_entries.append(
                {
                    "experiment_name": exp_name,
                    "dataset": ds_name,
                    "config": cfg_path,
                    "config_hash": cfg_hash,
                    "dataset_hash": ds_hash,
                    "run_id": run_id,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            )

    _write_outputs(exp_name, metrics_rows, manifest_entries)
    return metrics_rows


def _write_outputs(
    exp_name: str,
    rows: list[dict],
    manifest_entries: list[dict],
) -> None:
    metrics_dir = Path("results/metrics")
    metrics_dir.mkdir(parents=True, exist_ok=True)

    csv_path = metrics_dir / f"{exp_name}_metrics.csv"
    if rows:
        fieldnames = list(rows[0].keys())
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    md_path = metrics_dir / f"{exp_name}_summary.md"
    if rows:
        headers = list(rows[0].keys())
        lines = [
            f"# {exp_name} Summary",
            "",
            "| " + " | ".join(headers) + " |",
            "| " + " | ".join(["---"] * len(headers)) + " |",
        ]
        for r in rows:
            lines.append("| " + " | ".join(str(r[h]) for h in headers) + " |")
        md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    manifest_path = Path("results/manifest.json")
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    existing: list[dict] = []
    if manifest_path.is_file():
        loaded = json.loads(manifest_path.read_text(encoding="utf-8"))
        if isinstance(loaded, list):
            existing = loaded
    existing.extend(manifest_entries)
    manifest_path.write_text(json.dumps(existing, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run arbitration-bench ablation suite.")
    parser.add_argument("--config", required=True, help="Path to experiment YAML config.")
    parser.add_argument("--dry-run", action="store_true", help="Use MockLLMProvider offline.")
    parser.add_argument("--n-samples-override", type=int, default=None)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    exp_cfg = load_config(args.config)
    asyncio.run(
        _run_experiment(
            exp_cfg=exp_cfg,
            dry_run=args.dry_run,
            n_samples_override=args.n_samples_override,
            limit=args.limit,
        )
    )


if __name__ == "__main__":
    main()
