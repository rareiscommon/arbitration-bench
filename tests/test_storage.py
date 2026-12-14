"""Unit tests for VerdictStore SQLite + JSONL persistence (src/storage.py)."""

import json
from pathlib import Path

from src.schemas import CriticReport, Disagreement, FinalVerdict, FlaggedIssue
from src.storage import VerdictStore


def _make_critic(
    critic_id: str,
    score: int,
    issues: list[FlaggedIssue] | None = None,
) -> CriticReport:
    return CriticReport(
        critic_id=critic_id,
        model_name=f"model-{critic_id}",
        accuracy_score=score,
        logic_score=score,
        completeness_score=score,
        issues=issues or [],
        self_confidence=0.85,
        token_usage={"tokens_in": 100, "tokens_out": 50, "cost_usd": 0.001},
        latency_ms=25.0,
        seed=42,
        prompt_variant="v1",
        raw_response="{}",
    )


def _make_verdict(
    flawed: bool,
    confirmed: list[FlaggedIssue] | None = None,
    dismissed: list[dict] | None = None,
) -> FinalVerdict:
    return FinalVerdict(
        overall_score=3.5 if flawed else 8.5,
        calibrated_confidence=0.9,
        raw_confidence=0.9,
        is_hallucinated_or_flawed=flawed,
        confirmed_issues=confirmed or [],
        dismissed_issues=dismissed or [],
        disagreement_resolutions=[],
        executive_summary="Summary text.",
        metadata={"tokens_in": 200, "tokens_out": 80, "latency_ms": 40.0, "cost_usd": 0.002},
    )


def test_save_and_get_verdict_round_trip_and_jsonl_trace(tmp_path: Path) -> None:
    db_path = tmp_path / "verdicts.db"
    traces_dir = tmp_path / "traces"
    store = VerdictStore(db_path=db_path, traces_dir=traces_dir)

    issue = FlaggedIssue(
        dimension="accuracy",
        quote="Water freezes at 50C.",
        description="False freezing point.",
        severity=5,
        suggested_failure_type="hallucinated_fact",
    )
    reports = [_make_critic("Critic_A", 2, [issue]), _make_critic("Critic_B", 4)]
    disagreements = [
        Disagreement(
            disagreement_type="score_spread",
            dimension="accuracy",
            involved_critics=["Critic_A", "Critic_B"],
            evidence=[issue],
            detail="Spread of 2 on accuracy.",
        )
    ]
    verdict = _make_verdict(flawed=True, confirmed=[issue])

    verdict_id = store.save_verdict(
        run_id="run-1",
        panel_config_name="heterogeneous_panel",
        sample_id="s-001",
        prompt="When does water freeze?",
        candidate_output="Water freezes at 50C.",
        verdict=verdict,
        critic_reports=reports,
        critic_failures=[],
        disagreements=disagreements,
        routing_path="adjudicate",
        metadata={"seed": 42},
    )

    loaded = store.get_verdict(verdict_id)
    assert loaded is not None
    assert loaded["verdict_id"] == verdict_id
    assert loaded["run_id"] == "run-1"
    assert loaded["prompt"] == "When does water freeze?"
    assert loaded["is_hallucinated_or_flawed"] is True
    assert len(loaded["critic_reports"]) == 2
    assert len(loaded["issues"]) == 1
    assert loaded["issues"][0]["status"] == "confirmed"
    assert loaded["issues"][0]["failure_type"] == "hallucinated_fact"
    assert len(loaded["disagreements"]) == 1
    assert loaded["disagreements"][0]["involved_critics"] == ["Critic_A", "Critic_B"]

    trace_file = traces_dir / "run-1.jsonl"
    assert trace_file.is_file()
    lines = trace_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    trace_entry = json.loads(lines[0])
    assert trace_entry["verdict_id"] == verdict_id
    assert "content_hash" in trace_entry


def test_get_analytics_overrule_rate_on_three_verdicts(tmp_path: Path) -> None:
    store = VerdictStore(db_path=tmp_path / "verdicts.db", traces_dir=tmp_path / "traces")
    issue_a = FlaggedIssue(
        dimension="accuracy",
        quote="Wrong claim",
        description="Hallucination",
        severity=4,
        suggested_failure_type="hallucinated_fact",
    )

    # Verdict 1: Final flawed=True. Critic_A says flawed (score 2), Critic_B says pass (score 5) -> B overruled
    store.save_verdict(
        run_id="run-a",
        panel_config_name="heterogeneous_panel",
        sample_id="s1",
        prompt="p1",
        candidate_output="c1",
        verdict=_make_verdict(flawed=True, confirmed=[issue_a]),
        critic_reports=[_make_critic("Critic_A", 2, [issue_a]), _make_critic("Critic_B", 5)],
        critic_failures=[],
        disagreements=[
            Disagreement(
                disagreement_type="score_spread",
                dimension="accuracy",
                involved_critics=["Critic_A", "Critic_B"],
                evidence=[issue_a],
                detail="Spread 3",
            )
        ],
        routing_path="adjudicate",
    )

    # Verdict 2: Final flawed=False. Both Critic_A and Critic_B say pass (score 5) -> 0 overrules
    store.save_verdict(
        run_id="run-a",
        panel_config_name="heterogeneous_panel",
        sample_id="s2",
        prompt="p2",
        candidate_output="c2",
        verdict=_make_verdict(flawed=False),
        critic_reports=[_make_critic("Critic_A", 5), _make_critic("Critic_B", 5)],
        critic_failures=[],
        disagreements=[],
        routing_path="short_circuit",
    )

    # Verdict 3: Final flawed=False. Critic_A says flawed (score 2), Critic_B says pass (score 4) -> A overruled
    store.save_verdict(
        run_id="run-a",
        panel_config_name="heterogeneous_panel",
        sample_id="s3",
        prompt="p3",
        candidate_output="c3",
        verdict=_make_verdict(flawed=False),
        critic_reports=[_make_critic("Critic_A", 2), _make_critic("Critic_B", 4)],
        critic_failures=[],
        disagreements=[],
        routing_path="adjudicate",
    )

    analytics = store.get_analytics()
    assert analytics["verdict_count"] == 3
    assert abs(analytics["overrule_rate_per_critic"]["Critic_A"] - (1 / 3)) < 1e-6
    assert abs(analytics["overrule_rate_per_critic"]["Critic_B"] - (1 / 3)) < 1e-6
    assert analytics["failure_type_distribution"] == {"hallucinated_fact": 1}
    assert abs(analytics["disagreement_frequency"] - (1 / 3)) < 1e-6
    assert analytics["mean_cost_usd"] > 0.0
    assert analytics["mean_latency_ms"] > 0.0

    # Verify 3 JSONL lines appended to run-a.jsonl
    trace_lines = (tmp_path / "traces" / "run-a.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(trace_lines) == 3
