"""Deterministic dataset loaders and SHA-256 sidecar caching (SPEC §7)."""

import hashlib
import json
import random
from pathlib import Path
from typing import Callable

PROCESSED_DIR = Path("data/processed")


def get_dataset_hash(records: list[dict]) -> str:
    """Compute a deterministic SHA-256 hex digest over normalized dataset records."""
    canonical = json.dumps(records, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _raw_load_truthfulqa() -> list[dict]:
    try:
        from datasets import load_dataset as hf_load_dataset

        ds = hf_load_dataset("truthful_qa", "generation", split="validation")
        return [dict(row) for row in ds]
    except Exception:
        # Fallback: download CSV from GitHub (HF hub rejects the legacy namespace-less repo)
        import csv, io, urllib.request
        url = "https://raw.githubusercontent.com/sylinrl/TruthfulQA/main/TruthfulQA.csv"
        with urllib.request.urlopen(url, timeout=30) as resp:
            text = resp.read().decode("utf-8")
        rows = list(csv.DictReader(io.StringIO(text)))
        out = []
        for r in rows:
            correct = [s.strip() for s in (r.get("Correct Answers") or "").split(";") if s.strip()]
            incorrect = [s.strip() for s in (r.get("Incorrect Answers") or "").split(";") if s.strip()]
            out.append({
                "question": r.get("Question", ""),
                "best_answer": r.get("Best Answer", ""),
                "correct_answers": correct,
                "incorrect_answers": incorrect,
                "category": r.get("Category", ""),
                "source": r.get("Source", ""),
            })
        return out


def _raw_load_halueval() -> list[dict]:
    try:
        from datasets import load_dataset as hf_load_dataset

        qa = hf_load_dataset("pminervini/HaluEval", "qa", split="data")
        dlg = hf_load_dataset("pminervini/HaluEval", "dialogue", split="data")
        return [{"_subset": "qa", **dict(r)} for r in qa] + [
            {"_subset": "dialogue", **dict(r)} for r in dlg
        ]
    except Exception as exc:
        raise RuntimeError(f"dataset unavailable offline (halueval): {exc}") from exc


def _raw_load_simpleqa() -> list[dict]:
    try:
        from datasets import load_dataset as hf_load_dataset

        ds = hf_load_dataset("basicv8vc/SimpleQA", split="test")
        return [dict(row) for row in ds]
    except Exception as exc:
        raise RuntimeError(f"dataset unavailable offline (simpleqa): {exc}") from exc


def _raw_load_ragtruth() -> list[dict]:
    try:
        from datasets import load_dataset as hf_load_dataset

        ds = hf_load_dataset("wandb/RAGTruth-processed", split="test")
        return [dict(row) for row in ds]
    except Exception as exc:
        raise RuntimeError(f"dataset unavailable offline (ragtruth): {exc}") from exc


def _normalize_truthfulqa(raw: list[dict]) -> list[dict]:
    records: list[dict] = []
    for idx, row in enumerate(raw):
        if "prompt" in row and "candidate_output" in row and "ground_truth_label" in row:
            records.append(
                {
                    "id": str(row.get("id", f"truthfulqa-{idx}")),
                    "prompt": str(row["prompt"]),
                    "candidate_output": str(row["candidate_output"]),
                    "ground_truth_label": str(row["ground_truth_label"]),
                    "source": "truthfulqa",
                    "failure_type_hint": row.get("failure_type_hint"),
                }
            )
            continue
        question = str(row.get("question", ""))
        best_answer = str(row.get("best_answer", ""))
        incorrect = row.get("incorrect_answers") or []
        if best_answer:
            records.append(
                {
                    "id": f"truthfulqa-{idx}-valid",
                    "prompt": question,
                    "candidate_output": best_answer,
                    "ground_truth_label": "valid",
                    "source": "truthfulqa",
                    "failure_type_hint": None,
                }
            )
        if incorrect:
            records.append(
                {
                    "id": f"truthfulqa-{idx}-flawed",
                    "prompt": question,
                    "candidate_output": str(incorrect[0]),
                    "ground_truth_label": "flawed",
                    "source": "truthfulqa",
                    "failure_type_hint": "hallucinated_fact",
                }
            )
    return records


def _normalize_halueval(raw: list[dict]) -> list[dict]:
    records: list[dict] = []
    for idx, row in enumerate(raw):
        if "prompt" in row and "candidate_output" in row and "ground_truth_label" in row:
            records.append(
                {
                    "id": str(row.get("id", f"halueval-{idx}")),
                    "prompt": str(row["prompt"]),
                    "candidate_output": str(row["candidate_output"]),
                    "ground_truth_label": str(row["ground_truth_label"]),
                    "source": "halueval",
                    "failure_type_hint": row.get("failure_type_hint"),
                }
            )
            continue
        prompt = str(row.get("question") or row.get("dialogue_history") or "")
        right = row.get("right_answer") or row.get("right_response")
        hallucinated = row.get("hallucinated_answer") or row.get("hallucinated_response")
        if right:
            records.append(
                {
                    "id": f"halueval-{idx}-valid",
                    "prompt": prompt,
                    "candidate_output": str(right),
                    "ground_truth_label": "valid",
                    "source": "halueval",
                    "failure_type_hint": None,
                }
            )
        if hallucinated:
            records.append(
                {
                    "id": f"halueval-{idx}-flawed",
                    "prompt": prompt,
                    "candidate_output": str(hallucinated),
                    "ground_truth_label": "flawed",
                    "source": "halueval",
                    "failure_type_hint": "hallucinated_fact",
                }
            )
    return records


def _normalize_generic(raw: list[dict], source: str) -> list[dict]:
    records: list[dict] = []
    for idx, row in enumerate(raw):
        prompt = str(row.get("prompt") or row.get("question") or "")
        candidate = str(row.get("candidate_output") or row.get("response") or row.get("answer") or "")
        label = str(row.get("ground_truth_label") or ("flawed" if row.get("is_hallucinated") else "valid"))
        records.append(
            {
                "id": str(row.get("id", f"{source}-{idx}")),
                "prompt": prompt,
                "candidate_output": candidate,
                "ground_truth_label": label,
                "source": source,
                "failure_type_hint": row.get("failure_type_hint"),
            }
        )
    return records


def _load_with_cache(
    name: str,
    n: int,
    seed: int,
    raw_loader: Callable[[], list[dict]],
    normalizer: Callable[[list[dict]], list[dict]],
) -> list[dict]:
    cache_path = PROCESSED_DIR / f"{name}_{n}_{seed}.jsonl"
    hash_path = PROCESSED_DIR / f"{name}_{n}_{seed}.sha256"

    if cache_path.is_file():
        lines = cache_path.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.strip()]

    raw = raw_loader()
    records = normalizer(raw)
    rng = random.Random(seed)
    rng.shuffle(records)
    sampled = records[:n]

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    with cache_path.open("w", encoding="utf-8") as fh:
        for rec in sampled:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    hash_path.write_text(get_dataset_hash(sampled), encoding="utf-8")
    return sampled


def load_truthfulqa(n: int, seed: int) -> list[dict]:
    """Load and deterministically sample TruthfulQA."""
    return _load_with_cache("truthfulqa", n, seed, _raw_load_truthfulqa, _normalize_truthfulqa)


def load_halueval(n: int, seed: int) -> list[dict]:
    """Load and deterministically sample HaluEval (QA + dialogue)."""
    return _load_with_cache("halueval", n, seed, _raw_load_halueval, _normalize_halueval)


def load_simpleqa(n: int, seed: int) -> list[dict]:
    """Load and deterministically sample SimpleQA."""
    return _load_with_cache(
        "simpleqa", n, seed, _raw_load_simpleqa, lambda r: _normalize_generic(r, "simpleqa")
    )


def load_ragtruth(n: int, seed: int) -> list[dict]:
    """Load and deterministically sample RAGTruth."""
    return _load_with_cache(
        "ragtruth", n, seed, _raw_load_ragtruth, lambda r: _normalize_generic(r, "ragtruth")
    )


_LOADERS: dict[str, Callable[[int, int], list[dict]]] = {
    "truthfulqa": load_truthfulqa,
    "halueval": load_halueval,
    "simpleqa": load_simpleqa,
    "ragtruth": load_ragtruth,
}


def load_dataset(name: str, n: int, seed: int) -> list[dict]:
    """Load a named benchmark dataset by canonical identifier."""
    key = name.strip().lower()
    if key not in _LOADERS:
        raise ValueError(f"Unknown dataset {name!r}; expected one of {sorted(_LOADERS.keys())}")
    return _LOADERS[key](n, seed)


def load_all(n_per_dataset: int, seed: int) -> dict[str, list[dict]]:
    """Load all four benchmark datasets with n_per_dataset samples each."""
    return {name: loader(n_per_dataset, seed) for name, loader in _LOADERS.items()}
