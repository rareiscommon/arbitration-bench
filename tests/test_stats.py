"""Unit tests for statistical uncertainty and significance tests (experiments/stats.py)."""

from experiments.stats import (
    bootstrap_ci,
    mcnemar,
    paired_bootstrap_diff,
    power_note,
)


def test_bootstrap_ci_constant_and_distributed() -> None:
    assert bootstrap_ci([0.75, 0.75, 0.75, 0.75]) == (0.75, 0.75)

    vals = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    low, high = bootstrap_ci(vals, n_resamples=500, seed=42)
    mean = sum(vals) / len(vals)
    assert low < mean < high


def test_mcnemar_exact_and_chisquare_paths() -> None:
    # <25 discordant pairs -> exact binomial path
    labels = [True] * 20
    preds_a = [True] * 18 + [False] * 2
    preds_b = [True] * 10 + [False] * 10
    exact_res = mcnemar(preds_a, preds_b, labels)
    assert exact_res["p_value"] < 0.05

    # >=25 discordant pairs -> chi-square continuity-corrected path
    labels_lg = [True] * 40
    preds_a_lg = [True] * 36 + [False] * 4
    preds_b_lg = [True] * 10 + [False] * 30
    chi_res = mcnemar(preds_a_lg, preds_b_lg, labels_lg)
    assert chi_res["statistic"] > 10.0
    assert chi_res["p_value"] < 0.001


def test_paired_bootstrap_diff_identical_and_shifted() -> None:
    arr = [0.2, 0.4, 0.6, 0.8, 0.5]
    same = paired_bootstrap_diff(arr, arr, n_resamples=500, seed=42)
    assert abs(same["mean_diff"]) < 1e-9
    assert same["ci_low"] <= 0.0 <= same["ci_high"]

    shifted = paired_bootstrap_diff([x + 0.5 for x in arr], arr, n_resamples=500, seed=42)
    assert shifted["mean_diff"] > 0.4
    assert shifted["ci_low"] > 0.0


def test_power_note_returns_readable_string() -> None:
    note = power_note(0.1, 200)
    assert "n=200" in note
    assert "delta=0.100" in note
