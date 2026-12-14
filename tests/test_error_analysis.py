"""Unit tests for error analysis and adjudicator overrule auditing."""

from pathlib import Path

from experiments.error_analysis import (
    adjudicator_error_rate,
    failure_by_adjudicator_action,
    failure_by_critic,
    failure_taxonomy_distribution,
    load_review,
    sample_adjudicator_overrules,
    write_pending_review,
)


def _sample_verdicts() -> list[dict]:
    return [
        {
            "verdict_id": "v1",
            "source": "truthfulqa",
            "confirmed_issues": [
                {"dimension": "accuracy", "quote": "q1", "suggested_failure_type": "hallucinated_fact"}
            ],
            "dismissed_issues": [
                {"issue": {"dimension": "logic", "quote": "q2", "suggested_failure_type": "logical_fallacy"}}
            ],
            "critic_reports": [
                {
                    "critic_id": "Critic_A",
                    "issues": [{"dimension": "accuracy", "quote": "q1", "suggested_failure_type": "hallucinated_fact"}],
                },
                {
                    "critic_id": "Critic_B",
                    "issues": [{"dimension": "logic", "quote": "q2", "suggested_failure_type": "logical_fallacy"}],
                },
            ],
        },
        {
            "verdict_id": "v2",
            "source": "halueval",
            "confirmed_issues": [
                {"dimension": "completeness", "quote": "q3", "suggested_failure_type": "scope_miss"}
            ],
            "dismissed_issues": [],
            "critic_reports": [
                {
                    "critic_id": "Critic_A",
                    "issues": [{"dimension": "completeness", "quote": "q3", "suggested_failure_type": "scope_miss"}],
                }
            ],
        },
    ]


def test_failure_taxonomy_distribution_and_by_critic() -> None:
    verdicts = _sample_verdicts()
    tax = failure_taxonomy_distribution(verdicts)
    assert tax["hallucinated_fact"] == 1
    assert tax["scope_miss"] == 1
    assert tax["per_dataset"]["truthfulqa"] == {"hallucinated_fact": 1}
    assert tax["per_dataset"]["halueval"] == {"scope_miss": 1}

    by_critic = failure_by_critic(verdicts)
    assert by_critic["Critic_A"] == {"hallucinated_fact": 1, "scope_miss": 1}
    assert by_critic["Critic_B"] == {"logical_fallacy": 1}

    by_action = failure_by_adjudicator_action(verdicts)
    assert by_action["hallucinated_fact"] == {"confirmed": 1, "dismissed": 0}
    assert by_action["logical_fallacy"] == {"confirmed": 0, "dismissed": 1}


def test_sample_overrules_and_adjudicator_error_rate(tmp_path: Path) -> None:
    verdicts = _sample_verdicts()
    sampled = sample_adjudicator_overrules(verdicts, n=30, seed=42)
    assert len(sampled) == 1
    assert sampled[0]["verdict_id"] == "v1"
    assert sampled[0]["human_review"] == "pending"

    pending_file = tmp_path / "pending.jsonl"
    write_pending_review(sampled, pending_file)
    loaded = load_review(pending_file)
    assert len(loaded) == 1

    reviewed = [
        {"verdict_id": "v1", "review_label": "correct"},
        {"verdict_id": "v2", "review_label": "overruled_correct_critic"},
        {"verdict_id": "v3", "review_label": "missed_real_issue"},
        {"verdict_id": "v4", "review_label": "correct"},
    ]
    err = adjudicator_error_rate(reviewed)
    assert err["n"] == 4
    assert err["error_rate"] == 0.5
    assert err["error_modes"] == {
        "missed_real_issue": 1,
        "overruled_correct_critic": 1,
    }
