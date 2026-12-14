"""Error analysis, failure taxonomy distribution, and adjudicator overrule audit (SPEC §14)."""

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from src.storage import VerdictStore

VALID_REVIEW_LABELS = frozenset(
    {
        "correct",
        "overruled_correct_critic",
        "missed_real_issue",
        "hallucinated_resolution",
        "dismissed_on_weak_reasoning",
    }
)


def _iter_confirmed_issues(verdict: dict) -> list[dict]:
    if "confirmed_issues" in verdict:
        return list(verdict.get("confirmed_issues", []))
    return [
        iss
        for iss in verdict.get("issues", [])
        if isinstance(iss, dict) and iss.get("status") == "confirmed"
    ]


def _iter_dismissed_issues(verdict: dict) -> list[dict]:
    if "dismissed_issues" in verdict:
        out: list[dict] = []
        for item in verdict.get("dismissed_issues", []):
            out.append(item.get("issue", item) if isinstance(item, dict) else {})
        return out
    return [
        iss
        for iss in verdict.get("issues", [])
        if isinstance(iss, dict) and iss.get("status") == "dismissed"
    ]


def _issue_failure_type(issue: dict) -> str:
    return str(
        issue.get("suggested_failure_type") or issue.get("failure_type") or "unspecified"
    )


def failure_taxonomy_distribution(verdicts: list[dict]) -> dict:
    """Count confirmed failure types globally and per dataset source."""
    overall: Counter[str] = Counter()
    per_dataset: dict[str, Counter[str]] = defaultdict(Counter)

    for v in verdicts:
        source = str(
            v.get("source")
            or v.get("metadata", {}).get("dataset_name")
            or "unknown"
        )
        for iss in _iter_confirmed_issues(v):
            ftype = _issue_failure_type(iss)
            overall[ftype] += 1
            per_dataset[source][ftype] += 1

    result: dict = dict(sorted(overall.items()))
    result["per_dataset"] = {
        src: dict(sorted(cnts.items())) for src, cnts in sorted(per_dataset.items())
    }
    return result


def failure_by_critic(verdicts: list[dict]) -> dict:
    """Count flagged failure types per critic_id."""
    by_critic: dict[str, Counter[str]] = defaultdict(Counter)
    for v in verdicts:
        for report in v.get("critic_reports", []):
            cid = str(report["critic_id"])
            for iss in report.get("issues", []):
                by_critic[cid][_issue_failure_type(iss)] += 1
    return {cid: dict(sorted(cnts.items())) for cid, cnts in sorted(by_critic.items())}


def failure_by_adjudicator_action(verdicts: list[dict]) -> dict:
    """Count confirmed vs dismissed occurrences per failure_type."""
    actions: dict[str, dict[str, int]] = defaultdict(
        lambda: {"confirmed": 0, "dismissed": 0}
    )
    for v in verdicts:
        for iss in _iter_confirmed_issues(v):
            actions[_issue_failure_type(iss)]["confirmed"] += 1
        for iss in _iter_dismissed_issues(v):
            actions[_issue_failure_type(iss)]["dismissed"] += 1
    return {ftype: dict(counts) for ftype, counts in sorted(actions.items())}


def sample_adjudicator_overrules(
    verdicts: list[dict],
    n: int = 30,
    seed: int = 42,
) -> list[dict]:
    """Sample up to n verdicts where the adjudicator dismissed >=1 critic issue."""
    overruled = [v for v in verdicts if len(_iter_dismissed_issues(v)) > 0]
    rng = random.Random(seed)
    shuffled = list(overruled)
    rng.shuffle(shuffled)
    return [{**v, "human_review": "pending"} for v in shuffled[:n]]


def write_pending_review(
    verdicts: list[dict],
    path: str | Path = "data/error_analysis/adjudicator_review_pending.jsonl",
) -> None:
    """Write sampled overruled verdicts to JSONL for human review."""
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8") as fh:
        for row in verdicts:
            fh.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")


def load_review(path: str | Path) -> list[dict]:
    """Load human-reviewed adjudicator overrule records from JSONL."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def adjudicator_error_rate(reviewed: list[dict]) -> dict:
    """Compute adjudicator error rate and error-mode counts from reviewed verdicts."""
    if not reviewed:
        return {"n": 0, "error_rate": 0.0, "error_modes": {}}

    error_modes: Counter[str] = Counter()
    errors = 0
    for row in reviewed:
        label = str(row.get("review_label", "correct"))
        if label not in VALID_REVIEW_LABELS:
            raise ValueError(f"Invalid review_label: {label!r}")
        if label != "correct":
            errors += 1
            error_modes[label] += 1

    return {
        "n": len(reviewed),
        "error_rate": float(errors / len(reviewed)),
        "error_modes": dict(sorted(error_modes.items())),
    }


def write_error_analysis_doc(
    verdicts: list[dict],
    out_path: str | Path = "docs/error_analysis.md",
) -> Path:
    """Write docs/error_analysis.md with taxonomy tables and Examples placeholder."""
    tax = failure_taxonomy_distribution(verdicts)
    actions = failure_by_adjudicator_action(verdicts)

    lines = [
        "# Error Analysis & Failure Taxonomy",
        "",
        f"Total verdicts analyzed: {len(verdicts)}",
        "",
        "## Failure Taxonomy Distribution",
        "",
        "| Failure Type | Confirmed | Dismissed |",
        "| --- | --- | --- |",
    ]
    all_types = sorted(set(actions.keys()) | {k for k in tax.keys() if k != "per_dataset"})
    if not all_types:
        lines.append("| (none) | 0 | 0 |")
    else:
        for ftype in all_types:
            act = actions.get(ftype, {"confirmed": 0, "dismissed": 0})
            lines.append(f"| {ftype} | {act['confirmed']} | {act['dismissed']} |")

    lines.extend(
        [
            "",
            "## Examples",
            "",
            "_Pending human review of sampled adjudicator overrules (5-10 quoted examples)._",
            "",
        ]
    )

    dest = Path(out_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(lines), encoding="utf-8")
    return dest


def main() -> None:
    parser = argparse.ArgumentParser(description="Run error analysis on stored verdicts.")
    parser.add_argument("--run-id", required=True, help="Run ID to analyze.")
    parser.add_argument("--sample-n", type=int, default=30)
    args = parser.parse_args()

    store = VerdictStore("results/verdicts.db", "results/traces")
    recent = store.list_recent_verdicts(limit=10000)
    verdicts = [
        v
        for item in recent
        if item["run_id"] == args.run_id
        and (v := store.get_verdict(item["verdict_id"])) is not None
    ]
    sampled = sample_adjudicator_overrules(verdicts, n=args.sample_n, seed=42)
    write_pending_review(sampled)
    write_error_analysis_doc(verdicts)


if __name__ == "__main__":
    main()
