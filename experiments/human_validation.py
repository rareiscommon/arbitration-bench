"""Stratified human validation sampling, export, and self-consistency Kappa (SPEC §8)."""

import json
import math
import random
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from sklearn.metrics import cohen_kappa_score

PENDING_PATH = Path("data/human_labels/pending.jsonl")
LABELS_PATH = Path("data/human_labels/human_labels.jsonl")


def sample_for_labeling(
    all_records: dict[str, list[dict]],
    n: int,
    seed: int,
    output_path: str | Path | None = None,
) -> list[dict]:
    """Sample n records stratified by (source, ground_truth_label) and write pending.jsonl."""
    rng = random.Random(seed)
    strata: dict[tuple[str, str], list[dict]] = defaultdict(list)
    total = 0
    for source, records in sorted(all_records.items()):
        for rec in records:
            label = str(rec.get("ground_truth_label", "unknown"))
            strata[(str(rec.get("source", source)), label)].append(rec)
            total += 1

    target = min(n, total)
    sampled: list[dict] = []
    if total > 0 and target > 0:
        keys = sorted(strata.keys())
        allocations: dict[tuple[str, str], int] = {}
        remainders: list[tuple[float, tuple[str, str]]] = []
        allocated_sum = 0

        for key in keys:
            bucket = strata[key]
            rng.shuffle(bucket)
            exact = (len(bucket) / total) * target
            count = int(exact)
            allocations[key] = count
            allocated_sum += count
            remainders.append((exact - count, key))

        remainders.sort(key=lambda item: (-item[0], item[1]))
        for _, key in remainders[: target - allocated_sum]:
            if allocations[key] < len(strata[key]):
                allocations[key] += 1

        for key in keys:
            sampled.extend(strata[key][: allocations[key]])

    rng.shuffle(sampled)

    dest = Path(output_path) if output_path is not None else PENDING_PATH
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8") as fh:
        for rec in sampled:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    return sampled


def export_labels(
    labels: list[dict],
    output_path: str | Path | None = None,
) -> Path:
    """Validate and export human validation labels to human_labels.jsonl."""
    dest = Path(output_path) if output_path is not None else LABELS_PATH
    dest.parent.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(timezone.utc).isoformat()

    with dest.open("w", encoding="utf-8") as fh:
        for row in labels:
            normalized = {
                "id": str(row["id"]),
                "prompt": str(row["prompt"]),
                "candidate_output": str(row["candidate_output"]),
                "human_flawed": bool(row["human_flawed"]),
                "human_accuracy": int(row["human_accuracy"]),
                "human_logic": int(row["human_logic"]),
                "human_completeness": int(row["human_completeness"]),
                "human_failure_type": row.get("human_failure_type"),
                "labeler": str(row["labeler"]),
                "labeled_at": str(row.get("labeled_at") or now_iso),
            }
            fh.write(json.dumps(normalized, ensure_ascii=False) + "\n")

    return dest


def compute_self_consistency(
    re_labels_a: list[dict],
    relabels_b: list[dict],
) -> dict:
    """Compute agreement and Cohen's kappa across overlapping human re-labels."""
    by_id_b = {str(r["id"]): bool(r["human_flawed"]) for r in relabels_b}
    y_a: list[bool] = []
    y_b: list[bool] = []
    for row in re_labels_a:
        rid = str(row["id"])
        if rid in by_id_b:
            y_a.append(bool(row["human_flawed"]))
            y_b.append(by_id_b[rid])

    if not y_a:
        return {"n": 0, "agreement": 0.0, "kappa": 0.0}

    agreement = sum(a == b for a, b in zip(y_a, y_b)) / len(y_a)
    kappa = float(cohen_kappa_score(y_a, y_b))
    if math.isnan(kappa):
        kappa = 1.0 if y_a == y_b else 0.0

    return {"n": len(y_a), "agreement": float(agreement), "kappa": kappa}
