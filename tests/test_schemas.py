"""Unit tests for Pydantic v2 schemas in src/schemas.py."""

import pytest
from pydantic import ValidationError

from src.schemas import (
    CriticReport,
    Dimension,
    Disagreement,
    FailureType,
    FinalVerdict,
    FlaggedIssue,
)


def test_failure_type_has_exactly_ten_values() -> None:
    assert len(FailureType.__args__) == 10
    assert len(Dimension.__args__) == 3


def test_flagged_issue_round_trip_and_severity_bounds() -> None:
    issue = FlaggedIssue(
        dimension="accuracy",
        quote="Paris is in Germany.",
        description="Incorrect country.",
        severity=5,
        suggested_failure_type="hallucinated_fact",
    )
    restored = FlaggedIssue.model_validate_json(issue.model_dump_json())
    assert restored == issue

    with pytest.raises(ValidationError):
        FlaggedIssue(
            dimension="accuracy",
            quote="q",
            description="d",
            severity=0,
        )

    with pytest.raises(ValidationError):
        FlaggedIssue(
            dimension="accuracy",
            quote="q",
            description="d",
            severity=6,
        )


def test_critic_report_round_trip_and_bounds() -> None:
    report = CriticReport(
        critic_id="Critic_A",
        model_name="ollama/qwen2.5:14b",
        accuracy_score=4,
        logic_score=5,
        completeness_score=3,
        issues=[
            FlaggedIssue(
                dimension="completeness",
                quote="partial answer",
                description="Missing second part.",
                severity=3,
                suggested_failure_type="scope_miss",
            )
        ],
        self_confidence=0.82,
        token_usage={"tokens_in": 100, "tokens_out": 50},
        latency_ms=12.5,
        seed=42,
        prompt_variant="v1",
        raw_response="{}",
    )
    restored = CriticReport.model_validate_json(report.model_dump_json())
    assert restored == report

    with pytest.raises(ValidationError):
        report.model_copy(update={"accuracy_score": 6})
        CriticReport.model_validate({**report.model_dump(), "accuracy_score": 6})

    with pytest.raises(ValidationError):
        CriticReport.model_validate({**report.model_dump(), "self_confidence": 1.2})


def test_disagreement_round_trip() -> None:
    issue = FlaggedIssue(
        dimension="logic",
        quote="Therefore X.",
        description="Non-sequitur.",
        severity=4,
        suggested_failure_type="logical_fallacy",
    )
    dis = Disagreement(
        disagreement_type="missed_high_severity",
        dimension="logic",
        involved_critics=["Critic_A", "Critic_B"],
        evidence=[issue],
        detail="Critic_A flagged severity 4; Critic_B missed it.",
    )
    restored = Disagreement.model_validate_json(dis.model_dump_json())
    assert restored == dis


def test_final_verdict_round_trip_and_bounds() -> None:
    verdict = FinalVerdict(
        overall_score=7.5,
        calibrated_confidence=0.85,
        raw_confidence=0.85,
        is_hallucinated_or_flawed=False,
        confirmed_issues=[],
        dismissed_issues=[{"issue": {}, "overruled_by": "Adjudicator", "reasoning": "Minor."}],
        disagreement_resolutions=[{"dimension": "logic", "resolution": "Resolved."}],
        executive_summary="Solid response with minor stylistic notes.",
        metadata={"routing_path": "adjudicate"},
    )
    restored = FinalVerdict.model_validate_json(verdict.model_dump_json())
    assert restored == verdict

    with pytest.raises(ValidationError):
        FinalVerdict.model_validate({**verdict.model_dump(), "overall_score": 11.0})
