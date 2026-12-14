"""Unit tests for JSONL TraceWriter in src/tracing.py."""

import json
from pathlib import Path

import pytest

from src.tracing import TraceWriter


def test_trace_writer_creates_parent_dirs_and_appends_jsonl(tmp_path: Path) -> None:
    trace_file = tmp_path / "nested" / "dir" / "traces.jsonl"
    writer = TraceWriter(trace_file)

    h1 = writer.log({"event": "critic", "critic_id": "Critic_A", "score": 4})
    h2 = writer.log({"event": "adjudicate", "overall_score": 8.0})

    assert trace_file.is_file()
    lines = trace_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2

    rec1 = json.loads(lines[0])
    rec2 = json.loads(lines[1])
    assert rec1["content_hash"] == h1
    assert rec2["content_hash"] == h2
    assert "ts" in rec1 and "ts" in rec2


def test_trace_writer_identical_payloads_produce_identical_content_hash(
    tmp_path: Path,
) -> None:
    writer = TraceWriter(tmp_path / "traces.jsonl")
    payload_a = {"b": 2, "a": 1, "nested": {"x": "y"}}
    payload_b = {"nested": {"x": "y"}, "a": 1, "b": 2}

    hash_a = writer.log(payload_a)
    hash_b = writer.log(payload_b)

    assert hash_a == hash_b
    assert len(hash_a) == 64


def test_trace_writer_rejects_non_dict(tmp_path: Path) -> None:
    writer = TraceWriter(tmp_path / "traces.jsonl")
    with pytest.raises(ValueError, match="dict"):
        writer.log(["not", "a", "dict"])  # type: ignore[arg-type]
