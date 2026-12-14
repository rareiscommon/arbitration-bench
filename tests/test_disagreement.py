"""Unit tests for deterministic disagreement detection (src/disagreement.py)."""

from src.disagreement import detect
from src.schemas import CriticReport, FlaggedIssue


def _make_report(
    critic_id: str,
    accuracy: int = 4,
    logic: int = 4,
    completeness: int = 4,
    issues: list[FlaggedIssue] | None = None,
) -> CriticReport:
    return CriticReport(
        critic_id=critic_id,
        model_name="test-model",
        accuracy_score=accuracy,
        logic_score=logic,
        completeness_score=completeness,
        issues=issues or [],
        self_confidence=0.8,
        token_usage={"tokens_in": 10, "tokens_out": 10},
        latency_ms=10.0,
        seed=42,
        prompt_variant="v1",
        raw_response="{}",
    )


def test_detect_empty_and_single_critic_returns_empty() -> None:
    assert detect([]) == []
    assert detect([_make_report("Critic_A", accuracy=1)]) == []


def test_detect_all_agree_returns_empty() -> None:
    reports = [
        _make_report("Critic_A", accuracy=5, logic=5, completeness=5),
        _make_report("Critic_B", accuracy=5, logic=5, completeness=5),
        _make_report("Critic_C", accuracy=4, logic=4, completeness=4),
    ]
    assert detect(reports) == []


def test_score_spread_ignores_diff_of_one() -> None:
    reports = [
        _make_report("Critic_A", accuracy=4, logic=4, completeness=4),
        _make_report("Critic_B", accuracy=5, logic=3, completeness=5),
    ]
    assert detect(reports) == []


def test_score_spread_triggers_on_diff_ge_two() -> None:
    reports = [
        _make_report("Critic_A", accuracy=2, logic=4, completeness=4),
        _make_report("Critic_B", accuracy=4, logic=4, completeness=4),
        _make_report("Critic_C", accuracy=5, logic=4, completeness=4),
    ]
    found = detect(reports)
    assert len(found) == 1
    assert found[0].disagreement_type == "score_spread"
    assert found[0].dimension == "accuracy"
    assert set(found[0].involved_critics) == {"Critic_A", "Critic_B", "Critic_C"}


def test_score_spread_triggers_across_multiple_dimensions() -> None:
    reports = [
        _make_report("Critic_A", accuracy=2, logic=1, completeness=5),
        _make_report("Critic_B", accuracy=4, logic=5, completeness=2),
    ]
    found = detect(reports)
    dims = {d.dimension for d in found if d.disagreement_type == "score_spread"}
    assert dims == {"accuracy", "logic", "completeness"}


def test_missed_high_severity_triggers_when_severity_ge_4_and_other_missed() -> None:
    issue = FlaggedIssue(
        dimension="accuracy",
        quote="Water boils at 50C.",
        description="False boiling point at standard pressure.",
        severity=4,
        suggested_failure_type="hallucinated_fact",
    )
    reports = [
        _make_report("Critic_A", accuracy=3, issues=[issue]),
        _make_report("Critic_B", accuracy=4, issues=[]),
    ]
    found = detect(reports)
    types = [d.disagreement_type for d in found]
    assert "missed_high_severity" in types
    missed = next(d for d in found if d.disagreement_type == "missed_high_severity")
    assert missed.involved_critics == ["Critic_A", "Critic_B"]
    assert missed.evidence == [issue]


def test_missed_high_severity_ignores_severity_le_3() -> None:
    issue = FlaggedIssue(
        dimension="completeness",
        quote="Some detail.",
        description="Minor omission.",
        severity=3,
        suggested_failure_type="scope_miss",
    )
    reports = [
        _make_report("Critic_A", completeness=4, issues=[issue]),
        _make_report("Critic_B", completeness=4, issues=[]),
    ]
    assert detect(reports) == []


def test_polarity_conflict_triggers_on_opposing_severity_same_quote() -> None:
    high = FlaggedIssue(
        dimension="accuracy",
        quote="The Earth is flat.",
        description="Blatant factual error.",
        severity=5,
        suggested_failure_type="hallucinated_fact",
    )
    low = FlaggedIssue(
        dimension="accuracy",
        quote="  the earth is   flat. ",
        description="Metaphorical phrasing.",
        severity=1,
        suggested_failure_type="other",
    )
    reports = [
        _make_report("Critic_A", accuracy=4, issues=[high]),
        _make_report("Critic_B", accuracy=4, issues=[low]),
    ]
    found = detect(reports)
    assert len(found) == 1
    assert found[0].disagreement_type == "polarity_conflict"
    assert found[0].involved_critics == ["Critic_A", "Critic_B"]


def test_tie_breaking_and_missing_critic_two_of_three() -> None:
    # Only 2 critics reported (1 missing); deterministic ordering of involved_critics
    high = FlaggedIssue(
        dimension="logic",
        quote="A implies not A.",
        description="Contradiction.",
        severity=4,
        suggested_failure_type="logical_fallacy",
    )
    reports = [
        _make_report("Critic_C", logic=4, issues=[]),
        _make_report("Critic_A", logic=2, issues=[high]),
    ]
    found = detect(reports)
    assert {d.disagreement_type for d in found} == {"score_spread", "missed_high_severity"}
    for item in found:
        assert item.involved_critics == ["Critic_A", "Critic_C"]
