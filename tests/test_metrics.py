"""Unit tests for evaluation metrics in experiments/metrics.py."""

from sklearn.metrics import cohen_kappa_score

from experiments.metrics import (
    binary_metrics,
    brier,
    cohen_kappa,
    disagreement_frequency,
    ece,
    krippendorff_alpha,
    overrule_rate_per_critic,
    per_dataset_breakdown,
)


def test_binary_metrics_exact_prf1() -> None:
    preds = [True, True, False, False]
    labels = [True, False, False, False]
    m = binary_metrics(preds, labels)
    # TP=1, FP=1, TN=2, FN=0 -> P=0.5, R=1.0, F1=2/3, Acc=0.75
    assert abs(m["precision"] - 0.5) < 1e-6
    assert abs(m["recall"] - 1.0) < 1e-6
    assert abs(m["f1"] - (2 / 3)) < 1e-6
    assert abs(m["accuracy"] - 0.75) < 1e-6
    assert m["n"] == 4


def test_cohen_kappa_matches_sklearn() -> None:
    a = [True, False, True, True, False, False]
    b = [True, True, True, False, False, False]
    assert abs(cohen_kappa(a, b) - float(cohen_kappa_score(a, b))) < 1e-9


def test_krippendorff_alpha_agreement_and_disagreement() -> None:
    perfect = [[1, 1, 1], [2, 2, None], [3, 3, 3]]
    assert abs(krippendorff_alpha(perfect) - 1.0) < 1e-9

    # Chance/balanced disagreement across 2 categories
    disagree = [[0, 1], [1, 0], [0, 1], [1, 0]]
    assert krippendorff_alpha(disagree) <= 0.0


def test_ece_perfect_vs_overconfident_and_brier() -> None:
    perfect_ece = ece([0.0, 0.0, 1.0, 1.0], [False, False, True, True], n_bins=2)
    assert abs(perfect_ece) < 1e-6

    overconf_ece = ece([0.99, 0.99, 0.99, 0.99], [False, False, False, False], n_bins=2)
    assert overconf_ece > 0.95

    assert abs(brier([0.8, 0.2], [True, False]) - 0.04) < 1e-6


def test_overrule_rate_per_critic_and_per_dataset_breakdown() -> None:
    verdicts = [
        {
            "source": "truthfulqa",
            "is_hallucinated_or_flawed": True,
            "ground_truth_label": "flawed",
            "overall_score": 3.0,
            "calibrated_confidence": 0.9,
            "dismissed_issues": [
                {"issue": {"dimension": "logic", "quote": "q2"}}
            ],
            "critic_reports": [
                {"critic_id": "Critic_A", "issues": [{"dimension": "accuracy", "quote": "q1"}]},
                {"critic_id": "Critic_B", "issues": [{"dimension": "logic", "quote": "q2"}]},
            ],
            "disagreements": [{"disagreement_type": "score_spread"}],
        },
        {
            "source": "halueval",
            "is_hallucinated_or_flawed": False,
            "ground_truth_label": "valid",
            "overall_score": 8.5,
            "calibrated_confidence": 0.9,
            "dismissed_issues": [],
            "critic_reports": [
                {"critic_id": "Critic_A", "issues": []},
                {"critic_id": "Critic_B", "issues": []},
            ],
            "disagreements": [],
        },
    ]

    rates = overrule_rate_per_critic(verdicts)
    assert rates == {"Critic_A": 0.0, "Critic_B": 1.0}
    assert disagreement_frequency(verdicts) == 0.5

    bd = per_dataset_breakdown(verdicts)
    assert set(bd.keys()) == {"truthfulqa", "halueval"}
    assert bd["truthfulqa"]["f1"] == 1.0
    assert bd["halueval"]["accuracy"] == 1.0
