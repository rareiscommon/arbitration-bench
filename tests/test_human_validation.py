"""Unit tests for human validation sampling, export, and self-consistency."""

import json
from pathlib import Path

from experiments.human_validation import (
    compute_self_consistency,
    export_labels,
    sample_for_labeling,
)


def test_sample_for_labeling_writes_pending_jsonl(tmp_path: Path) -> None:
    all_records = {
        "truthfulqa": [
            {
                "id": f"tq-{i}",
                "prompt": f"p{i}",
                "candidate_output": f"c{i}",
                "ground_truth_label": "flawed" if i < 5 else "valid",
                "source": "truthfulqa",
                "failure_type_hint": None,
            }
            for i in range(10)
        ],
        "halueval": [
            {
                "id": f"he-{i}",
                "prompt": f"p{i}",
                "candidate_output": f"c{i}",
                "ground_truth_label": "flawed" if i < 5 else "valid",
                "source": "halueval",
                "failure_type_hint": None,
            }
            for i in range(10)
        ],
    }

    pending = tmp_path / "pending.jsonl"
    sampled = sample_for_labeling(all_records, n=8, seed=42, output_path=pending)
    assert len(sampled) == 8
    assert pending.is_file()
    lines = pending.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 8


def test_export_labels_writes_exact_schema(tmp_path: Path) -> None:
    labels = [
        {
            "id": "s1",
            "prompt": "What is 2+2?",
            "candidate_output": "5",
            "human_flawed": True,
            "human_accuracy": 1,
            "human_logic": 3,
            "human_completeness": 5,
            "human_failure_type": "hallucinated_fact",
            "labeler": "annotator_1",
        }
    ]
    out_path = export_labels(labels, output_path=tmp_path / "human_labels.jsonl")
    assert out_path.is_file()
    row = json.loads(out_path.read_text(encoding="utf-8").splitlines()[0])
    assert set(row.keys()) == {
        "id",
        "prompt",
        "candidate_output",
        "human_flawed",
        "human_accuracy",
        "human_logic",
        "human_completeness",
        "human_failure_type",
        "labeler",
        "labeled_at",
    }
    assert row["human_flawed"] is True


def test_compute_self_consistency_known_kappa() -> None:
    a = [
        {"id": "1", "human_flawed": True},
        {"id": "2", "human_flawed": True},
        {"id": "3", "human_flawed": False},
        {"id": "4", "human_flawed": False},
    ]
    b = [
        {"id": "1", "human_flawed": True},
        {"id": "2", "human_flawed": False},
        {"id": "3", "human_flawed": False},
        {"id": "4", "human_flawed": False},
    ]
    res = compute_self_consistency(a, b)
    assert res["n"] == 4
    assert res["agreement"] == 0.75
    # With p_a=0.5, p_b=0.25 -> p_e = 0.5*0.25 + 0.5*0.75 = 0.5 -> kappa = (0.75 - 0.5)/(1 - 0.5) = 0.5
    assert abs(res["kappa"] - 0.5) < 1e-6
