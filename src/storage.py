"""SQLite + JSONL persistence layer for arbitration-bench verdicts and analytics."""

import json
import sqlite3
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from src.schemas import CriticReport, Disagreement, FinalVerdict
from src.tracing import TraceWriter, compute_content_hash


class VerdictStore:
    """Stores arbitration verdicts in SQLite and appends audit traces to JSONL."""

    def __init__(self, db_path: str | Path, traces_dir: str | Path) -> None:
        self.db_path = Path(db_path)
        self.traces_dir = Path(traces_dir)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.traces_dir.mkdir(parents=True, exist_ok=True)
        schema_path = Path(__file__).with_name("storage_schema.sql")
        schema_sql = schema_path.read_text(encoding="utf-8")
        with self._connect() as conn:
            conn.executescript(schema_sql)

    def save_verdict(
        self,
        run_id: str,
        panel_config_name: str,
        sample_id: str | None,
        prompt: str,
        candidate_output: str,
        verdict: FinalVerdict,
        critic_reports: list[CriticReport],
        critic_failures: list[dict],
        disagreements: list[Disagreement],
        routing_path: str,
        metadata: dict | None = None,
    ) -> str:
        """Persist a verdict, its critic reports, issues, disagreements, and JSONL trace."""
        verdict_id = str(uuid.uuid4())
        created_at = datetime.now(timezone.utc).isoformat()
        extra_meta = metadata or {}
        seed = int(
            extra_meta.get(
                "seed",
                critic_reports[0].seed if critic_reports else 42,
            )
        )
        config_hash = str(
            extra_meta.get(
                "config_hash",
                compute_content_hash({"config_name": panel_config_name}),
            )
        )

        total_tokens_in = sum(
            int(r.token_usage.get("tokens_in", 0)) for r in critic_reports
        ) + int(verdict.metadata.get("tokens_in", 0))
        total_tokens_out = sum(
            int(r.token_usage.get("tokens_out", 0)) for r in critic_reports
        ) + int(verdict.metadata.get("tokens_out", 0))
        total_latency_ms = sum(float(r.latency_ms) for r in critic_reports) + float(
            verdict.metadata.get("latency_ms", 0.0)
        )
        cost_usd = sum(
            float(r.token_usage.get("cost_usd", 0.0)) for r in critic_reports
        ) + float(verdict.metadata.get("cost_usd", 0.0))

        merged_metadata = {
            **verdict.metadata,
            **extra_meta,
            "critic_failures": critic_failures,
            "disagreement_resolutions": verdict.disagreement_resolutions,
        }

        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO runs (
                    run_id, config_name, config_hash, dataset_name, dataset_hash, seed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    panel_config_name,
                    config_hash,
                    extra_meta.get("dataset_name"),
                    extra_meta.get("dataset_hash"),
                    seed,
                    created_at,
                ),
            )

            conn.execute(
                """
                INSERT INTO verdicts (
                    verdict_id, run_id, sample_id, prompt, candidate_output,
                    overall_score, raw_confidence, calibrated_confidence,
                    is_hallucinated_or_flawed, routing_path, executive_summary,
                    total_tokens_in, total_tokens_out, total_latency_ms, cost_usd,
                    metadata_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    verdict_id,
                    run_id,
                    sample_id,
                    prompt,
                    candidate_output,
                    verdict.overall_score,
                    verdict.raw_confidence,
                    verdict.calibrated_confidence,
                    int(verdict.is_hallucinated_or_flawed),
                    routing_path,
                    verdict.executive_summary,
                    total_tokens_in,
                    total_tokens_out,
                    total_latency_ms,
                    cost_usd,
                    json.dumps(merged_metadata, ensure_ascii=False, default=str),
                    created_at,
                ),
            )

            for report in critic_reports:
                conn.execute(
                    """
                    INSERT INTO critic_reports (
                        verdict_id, critic_id, model_name, accuracy_score,
                        logic_score, completeness_score, self_confidence,
                        latency_ms, raw_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        verdict_id,
                        report.critic_id,
                        report.model_name,
                        report.accuracy_score,
                        report.logic_score,
                        report.completeness_score,
                        report.self_confidence,
                        report.latency_ms,
                        report.model_dump_json(),
                    ),
                )

            for issue in verdict.confirmed_issues:
                conn.execute(
                    """
                    INSERT INTO issues (
                        verdict_id, status, dimension, failure_type,
                        quote, description, severity, resolution_reasoning
                    ) VALUES (?, 'confirmed', ?, ?, ?, ?, ?, NULL)
                    """,
                    (
                        verdict_id,
                        issue.dimension,
                        issue.suggested_failure_type,
                        issue.quote,
                        issue.description,
                        issue.severity,
                    ),
                )

            for item in verdict.dismissed_issues:
                issue_data = item.get("issue", item) if isinstance(item, dict) else {}
                reasoning = item.get("reasoning") if isinstance(item, dict) else None
                conn.execute(
                    """
                    INSERT INTO issues (
                        verdict_id, status, dimension, failure_type,
                        quote, description, severity, resolution_reasoning
                    ) VALUES (?, 'dismissed', ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        verdict_id,
                        issue_data.get("dimension", "accuracy"),
                        issue_data.get("suggested_failure_type"),
                        issue_data.get("quote", ""),
                        issue_data.get("description", ""),
                        int(issue_data.get("severity", 1)),
                        reasoning,
                    ),
                )

            for dis in disagreements:
                conn.execute(
                    """
                    INSERT INTO disagreements (
                        verdict_id, disagreement_type, dimension,
                        involved_critics_json, detail, resolution
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        verdict_id,
                        dis.disagreement_type,
                        dis.dimension,
                        json.dumps(dis.involved_critics),
                        dis.detail,
                        dis.resolution,
                    ),
                )

        trace_writer = TraceWriter(self.traces_dir / f"{run_id}.jsonl")
        trace_writer.log(
            {
                "verdict_id": verdict_id,
                "run_id": run_id,
                "panel_config_name": panel_config_name,
                "sample_id": sample_id,
                "prompt": prompt,
                "candidate_output": candidate_output,
                "routing_path": routing_path,
                "verdict": verdict.model_dump(),
                "critic_reports": [r.model_dump() for r in critic_reports],
                "critic_failures": critic_failures,
                "disagreements": [d.model_dump() for d in disagreements],
                "metadata": merged_metadata,
            }
        )

        return verdict_id

    def get_verdict(self, verdict_id: str) -> dict | None:
        """Fetch a full verdict record with nested critic_reports, issues, and disagreements."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM verdicts WHERE verdict_id = ?", (verdict_id,)
            ).fetchone()
            if row is None:
                return None

            report_rows = conn.execute(
                "SELECT raw_json FROM critic_reports WHERE verdict_id = ? ORDER BY id ASC",
                (verdict_id,),
            ).fetchall()
            issue_rows = conn.execute(
                "SELECT * FROM issues WHERE verdict_id = ? ORDER BY id ASC",
                (verdict_id,),
            ).fetchall()
            disagreement_rows = conn.execute(
                "SELECT * FROM disagreements WHERE verdict_id = ? ORDER BY id ASC",
                (verdict_id,),
            ).fetchall()

        return {
            "verdict_id": row["verdict_id"],
            "run_id": row["run_id"],
            "sample_id": row["sample_id"],
            "prompt": row["prompt"],
            "candidate_output": row["candidate_output"],
            "overall_score": row["overall_score"],
            "raw_confidence": row["raw_confidence"],
            "calibrated_confidence": row["calibrated_confidence"],
            "is_hallucinated_or_flawed": bool(row["is_hallucinated_or_flawed"]),
            "routing_path": row["routing_path"],
            "executive_summary": row["executive_summary"],
            "total_tokens_in": row["total_tokens_in"],
            "total_tokens_out": row["total_tokens_out"],
            "total_latency_ms": row["total_latency_ms"],
            "cost_usd": row["cost_usd"],
            "metadata": json.loads(row["metadata_json"]),
            "created_at": row["created_at"],
            "critic_reports": [json.loads(r["raw_json"]) for r in report_rows],
            "issues": [
                {
                    "status": r["status"],
                    "dimension": r["dimension"],
                    "failure_type": r["failure_type"],
                    "quote": r["quote"],
                    "description": r["description"],
                    "severity": r["severity"],
                    "resolution_reasoning": r["resolution_reasoning"],
                }
                for r in issue_rows
            ],
            "disagreements": [
                {
                    "disagreement_type": r["disagreement_type"],
                    "dimension": r["dimension"],
                    "involved_critics": json.loads(r["involved_critics_json"]),
                    "detail": r["detail"],
                    "resolution": r["resolution"],
                }
                for r in disagreement_rows
            ],
        }

    def list_recent_verdicts(self, limit: int = 50) -> list[dict]:
        """Return lightweight summaries of recent verdicts, newest first."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT verdict_id, run_id, sample_id, overall_score,
                       calibrated_confidence, is_hallucinated_or_flawed,
                       routing_path, total_latency_ms, cost_usd, created_at
                FROM verdicts
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            {
                "verdict_id": r["verdict_id"],
                "run_id": r["run_id"],
                "sample_id": r["sample_id"],
                "overall_score": r["overall_score"],
                "calibrated_confidence": r["calibrated_confidence"],
                "is_hallucinated_or_flawed": bool(r["is_hallucinated_or_flawed"]),
                "routing_path": r["routing_path"],
                "total_latency_ms": r["total_latency_ms"],
                "cost_usd": r["cost_usd"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    def get_analytics(self) -> dict:
        """Compute aggregate overrule rates, failure distribution, disagreement frequency, and cost."""
        with self._connect() as conn:
            agg_row = conn.execute(
                """
                SELECT COUNT(*) AS verdict_count,
                       COALESCE(AVG(cost_usd), 0.0) AS mean_cost_usd,
                       COALESCE(AVG(total_latency_ms), 0.0) AS mean_latency_ms
                FROM verdicts
                """
            ).fetchone()
            verdict_count = int(agg_row["verdict_count"])
            mean_cost_usd = float(agg_row["mean_cost_usd"])
            mean_latency_ms = float(agg_row["mean_latency_ms"])

            dis_count_row = conn.execute(
                "SELECT COUNT(DISTINCT verdict_id) AS cnt FROM disagreements"
            ).fetchone()
            disagreement_frequency = (
                float(dis_count_row["cnt"]) / verdict_count if verdict_count > 0 else 0.0
            )

            failure_rows = conn.execute(
                """
                SELECT COALESCE(failure_type, 'unspecified') AS ftype, COUNT(*) AS cnt
                FROM issues
                WHERE status = 'confirmed'
                GROUP BY ftype
                """
            ).fetchall()
            failure_type_distribution = {
                r["ftype"]: int(r["cnt"]) for r in failure_rows
            }

            critic_rows = conn.execute(
                """
                SELECT cr.critic_id, cr.raw_json, v.is_hallucinated_or_flawed
                FROM critic_reports cr
                JOIN verdicts v ON cr.verdict_id = v.verdict_id
                """
            ).fetchall()

        critic_totals: dict[str, int] = defaultdict(int)
        critic_overrules: dict[str, int] = defaultdict(int)
        for row in critic_rows:
            cid = row["critic_id"]
            report = json.loads(row["raw_json"])
            min_dim = min(
                int(report["accuracy_score"]),
                int(report["logic_score"]),
                int(report["completeness_score"]),
            )
            has_sev3 = any(int(iss.get("severity", 0)) >= 3 for iss in report.get("issues", []))
            critic_flawed = (min_dim <= 3) or has_sev3
            verdict_flawed = bool(row["is_hallucinated_or_flawed"])

            critic_totals[cid] += 1
            if critic_flawed != verdict_flawed:
                critic_overrules[cid] += 1

        overrule_rate_per_critic = {
            cid: critic_overrules[cid] / total
            for cid, total in sorted(critic_totals.items())
        }

        return {
            "overrule_rate_per_critic": overrule_rate_per_critic,
            "failure_type_distribution": failure_type_distribution,
            "disagreement_frequency": disagreement_frequency,
            "mean_cost_usd": mean_cost_usd,
            "mean_latency_ms": mean_latency_ms,
            "verdict_count": verdict_count,
        }
