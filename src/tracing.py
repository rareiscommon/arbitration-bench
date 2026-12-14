"""Deterministic JSONL trace logger with SHA-256 content hashing."""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def compute_content_hash(payload: dict) -> str:
    """Compute a deterministic SHA-256 hex digest for a JSON-serializable payload."""
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class TraceWriter:
    """Appends structured JSONL trace records with content_hash and UTC timestamp."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def log(self, record: dict) -> str:
        """Append a trace record as a JSONL line and return its content_hash."""
        if not isinstance(record, dict):
            raise ValueError(f"Trace record must be a dict, got {type(record).__name__}")

        content_hash = compute_content_hash(record)
        entry = {
            **record,
            "content_hash": content_hash,
            "ts": datetime.now(timezone.utc).isoformat(),
        }

        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")

        return content_hash
