"""Offline tests for dataset_loader using monkeypatched _raw_load functions."""

from pathlib import Path

import experiments.dataset_loader as dl


def _patch_all_raw(monkeypatch) -> None:
    monkeypatch.setattr(
        dl,
        "_raw_load_truthfulqa",
        lambda: [
            {
                "id": f"tq-{i}",
                "question": f"Q{i}?",
                "best_answer": f"Good {i}",
                "incorrect_answers": [f"Bad {i}"],
            }
            for i in range(6)
        ],
    )
    monkeypatch.setattr(
        dl,
        "_raw_load_halueval",
        lambda: [
            {
                "id": f"he-{i}",
                "question": f"HQ{i}?",
                "right_answer": f"Right {i}",
                "hallucinated_answer": f"Hallucinated {i}",
            }
            for i in range(6)
        ],
    )
    monkeypatch.setattr(
        dl,
        "_raw_load_simpleqa",
        lambda: [
            {
                "id": f"sq-{i}",
                "prompt": f"SQ{i}?",
                "candidate_output": f"Ans {i}",
                "ground_truth_label": "flawed" if i % 2 == 0 else "valid",
            }
            for i in range(6)
        ],
    )
    monkeypatch.setattr(
        dl,
        "_raw_load_ragtruth",
        lambda: [
            {
                "id": f"rt-{i}",
                "prompt": f"RT{i}?",
                "candidate_output": f"Resp {i}",
                "ground_truth_label": "flawed" if i % 2 == 0 else "valid",
            }
            for i in range(6)
        ],
    )


def test_deterministic_sampling_and_cache_round_trip(tmp_path: Path, monkeypatch) -> None:
    _patch_all_raw(monkeypatch)
    monkeypatch.setattr(dl, "PROCESSED_DIR", tmp_path / "processed")

    first = dl.load_truthfulqa(n=4, seed=42)
    cache_file = tmp_path / "processed" / "truthfulqa_4_42.jsonl"
    hash_file = tmp_path / "processed" / "truthfulqa_4_42.sha256"

    assert len(first) == 4
    assert cache_file.is_file()
    assert hash_file.is_file()
    assert hash_file.read_text(encoding="utf-8") == dl.get_dataset_hash(first)

    # Break _raw_load to prove second call hits cache instead of raw loader
    monkeypatch.setattr(
        dl,
        "_raw_load_truthfulqa",
        lambda: (_ for _ in ()).throw(AssertionError("Should have hit cache")),
    )
    second = dl.load_truthfulqa(n=4, seed=42)
    assert second == first
    assert dl.get_dataset_hash(second) == dl.get_dataset_hash(first)


def test_load_all_returns_four_datasets(tmp_path: Path, monkeypatch) -> None:
    _patch_all_raw(monkeypatch)
    monkeypatch.setattr(dl, "PROCESSED_DIR", tmp_path / "processed")

    all_data = dl.load_all(n_per_dataset=3, seed=42)
    assert set(all_data.keys()) == {"truthfulqa", "halueval", "simpleqa", "ragtruth"}
    for name, records in all_data.items():
        assert len(records) == 3
        assert all(r["source"] == name for r in records)
