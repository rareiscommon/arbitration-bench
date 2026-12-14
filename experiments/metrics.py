"""Evaluation metrics for arbitration-bench (SPEC §10)."""

import math
from collections import Counter, defaultdict

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    cohen_kappa_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def binary_metrics(
    preds: list[bool],
    labels: list[bool],
    scores: list[float] | None = None,
) -> dict:
    """Compute binary classification metrics and ROC-AUC."""
    if len(preds) != len(labels):
        raise ValueError("preds and labels must have equal length")
    if not labels:
        return {
            "precision": 0.0,
            "recall": 0.0,
            "f1": 0.0,
            "roc_auc": 0.0,
            "accuracy": 0.0,
            "n": 0,
        }

    y_true = [int(y) for y in labels]
    y_pred = [int(p) for p in preds]
    y_score = [float(s) for s in scores] if scores is not None else [float(p) for p in y_pred]

    if len(set(y_true)) < 2:
        auc = 0.0
    else:
        auc = float(roc_auc_score(y_true, y_score))

    return {
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "roc_auc": auc,
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "n": len(labels),
    }


def cohen_kappa(a: list[bool], b: list[bool]) -> float:
    """Compute Cohen's kappa between two binary label sequences."""
    if len(a) != len(b):
        raise ValueError("Input lists must have equal length")
    if not a:
        return 0.0
    k = float(cohen_kappa_score(a, b))
    if math.isnan(k):
        return 1.0 if a == b else 0.0
    return k


def krippendorff_alpha(items: list[list[int | None]]) -> float:
    """Compute nominal Krippendorff's alpha, handling missing (None) ratings."""
    units = [[val for val in row if val is not None] for row in items]
    units = [u for u in units if len(u) >= 2]
    total_n = sum(len(u) for u in units)
    if total_n < 2:
        return 1.0

    counts: Counter[int] = Counter()
    do_num = 0.0
    for unit in units:
        m_u = len(unit)
        unit_counts = Counter(unit)
        counts.update(unit_counts)
        disagree = sum(
            n_c * n_k
            for c, n_c in unit_counts.items()
            for k, n_k in unit_counts.items()
            if c != k
        )
        do_num += disagree / (m_u - 1)

    d_o = do_num / total_n
    de_num = sum(
        n_c * n_k
        for c, n_c in counts.items()
        for k, n_k in counts.items()
        if c != k
    )
    d_e = de_num / (total_n * (total_n - 1))
    if d_e == 0.0:
        return 1.0 if d_o == 0.0 else 0.0
    return 1.0 - (d_o / d_e)


def ece(confidences: list[float], labels: list[bool], n_bins: int = 10) -> float:
    """Compute Expected Calibration Error using equal-frequency bins."""
    if len(confidences) != len(labels):
        raise ValueError("confidences and labels must have equal length")
    n = len(confidences)
    if n == 0:
        return 0.0

    pairs = sorted(zip(confidences, [1.0 if y else 0.0 for y in labels]), key=lambda x: x[0])
    bins = np.array_split(np.asarray(pairs, dtype=float), min(n_bins, n))
    total_ece = 0.0
    for b in bins:
        if len(b) == 0:
            continue
        mean_conf = float(np.mean(b[:, 0]))
        mean_acc = float(np.mean(b[:, 1]))
        total_ece += (len(b) / n) * abs(mean_acc - mean_conf)
    return float(total_ece)


def brier(confidences: list[float], labels: list[bool]) -> float:
    """Compute Brier score for probabilistic confidence predictions."""
    if len(confidences) != len(labels):
        raise ValueError("confidences and labels must have equal length")
    if not confidences:
        return 0.0
    return float(
        sum((float(c) - (1.0 if y else 0.0)) ** 2 for c, y in zip(confidences, labels))
        / len(confidences)
    )


def overrule_rate_per_critic(verdicts: list[dict]) -> dict[str, float]:
    """For each critic, fraction of its flagged issues that ended up in dismissed_issues."""
    total_flagged: dict[str, int] = defaultdict(int)
    dismissed_flagged: dict[str, int] = defaultdict(int)
    seen_critics: set[str] = set()

    for v in verdicts:
        dismissed_keys: set[tuple[str, str]] = set()
        for item in v.get("dismissed_issues", []):
            inner = item.get("issue", item) if isinstance(item, dict) else {}
            dim = str(inner.get("dimension", ""))
            quote = str(inner.get("quote", "")).strip().lower()
            if quote:
                dismissed_keys.add((dim, quote))
        for item in v.get("issues", []):
            if isinstance(item, dict) and item.get("status") == "dismissed":
                dismissed_keys.add(
                    (str(item.get("dimension", "")), str(item.get("quote", "")).strip().lower())
                )

        for report in v.get("critic_reports", []):
            cid = str(report["critic_id"])
            seen_critics.add(cid)
            for iss in report.get("issues", []):
                total_flagged[cid] += 1
                key = (str(iss.get("dimension", "")), str(iss.get("quote", "")).strip().lower())
                if key in dismissed_keys:
                    dismissed_flagged[cid] += 1

    return {
        cid: (dismissed_flagged[cid] / total_flagged[cid] if total_flagged[cid] > 0 else 0.0)
        for cid in sorted(seen_critics)
    }


def disagreement_frequency(verdicts: list[dict]) -> float:
    """Fraction of verdicts that had at least one detected disagreement."""
    if not verdicts:
        return 0.0
    with_dis = sum(1 for v in verdicts if len(v.get("disagreements", [])) > 0)
    return float(with_dis / len(verdicts))


def per_dataset_breakdown(verdicts_with_source: list[dict]) -> dict:
    """Compute binary_metrics, ece, and brier grouped by source dataset."""
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in verdicts_with_source:
        grouped[str(row.get("source", "unknown"))].append(row)

    breakdown: dict[str, dict] = {}
    for source in sorted(grouped.keys()):
        rows = grouped[source]
        preds = [bool(r["is_hallucinated_or_flawed"]) for r in rows]
        labels = [
            bool(r["ground_truth_flawed"])
            if "ground_truth_flawed" in r
            else str(r.get("ground_truth_label", "")) == "flawed"
            for r in rows
        ]
        confs = [float(r.get("calibrated_confidence", 0.5)) for r in rows]
        scores = [float(r.get("overall_score", 5.0)) for r in rows]
        # Invert overall_score so higher score means lower flaw probability for ROC-AUC
        flaw_scores = [10.0 - s for s in scores]
        m = binary_metrics(preds, labels, scores=flaw_scores)
        m["ece"] = ece(confs, labels)
        m["brier"] = brier(confs, labels)
        breakdown[source] = m

    return breakdown
