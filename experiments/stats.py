"""Statistical uncertainty, paired significance tests, and power notes (SPEC §10)."""

import math
import random

import numpy as np
from scipy import stats


def bootstrap_ci(
    values: list[float],
    n_resamples: int = 1000,
    alpha: float = 0.05,
    seed: int = 42,
) -> tuple[float, float]:
    """Compute deterministic percentile bootstrap confidence interval."""
    if not values:
        raise ValueError("Cannot compute bootstrap_ci over empty values")
    arr = np.asarray(values, dtype=float)
    if np.all(arr == arr[0]):
        c = float(arr[0])
        return (c, c)

    rng = random.Random(seed)
    n = len(arr)
    means = [
        sum(arr[rng.randrange(n)] for _ in range(n)) / n
        for _ in range(n_resamples)
    ]
    low = float(np.percentile(means, (alpha / 2.0) * 100.0))
    high = float(np.percentile(means, (1.0 - alpha / 2.0) * 100.0))
    return (low, high)


def mcnemar(
    preds_a: list[bool],
    preds_b: list[bool],
    labels: list[bool],
) -> dict:
    """Run McNemar's test (exact binomial for <25 discordant pairs, else chi-square)."""
    if not (len(preds_a) == len(preds_b) == len(labels)):
        raise ValueError("preds_a, preds_b, and labels must have equal length")

    b = 0
    c = 0
    for pa, pb, y in zip(preds_a, preds_b, labels):
        ca = bool(pa) == bool(y)
        cb = bool(pb) == bool(y)
        if ca and not cb:
            b += 1
        elif not ca and cb:
            c += 1

    n_disc = b + c
    if n_disc == 0:
        return {"statistic": 0.0, "p_value": 1.0}

    if n_disc < 25:
        res = stats.binomtest(min(b, c), n_disc, 0.5, alternative="two-sided")
        return {"statistic": float(min(b, c)), "p_value": float(res.pvalue)}

    stat = ((abs(b - c) - 1.0) ** 2) / n_disc
    p_val = float(stats.chi2.sf(stat, df=1))
    return {"statistic": float(stat), "p_value": p_val}


def paired_bootstrap_diff(
    a: list[float],
    b: list[float],
    n_resamples: int = 1000,
    seed: int = 42,
) -> dict:
    """Compute paired bootstrap mean difference, 95% CI, and two-sided p-value."""
    if len(a) != len(b) or not a:
        raise ValueError("a and b must be non-empty and equal length")

    diffs = [float(x) - float(y) for x, y in zip(a, b)]
    mean_diff = sum(diffs) / len(diffs)

    rng = random.Random(seed)
    n = len(diffs)
    boot_means = [
        sum(diffs[rng.randrange(n)] for _ in range(n)) / n
        for _ in range(n_resamples)
    ]
    ci_low = float(np.percentile(boot_means, 2.5))
    ci_high = float(np.percentile(boot_means, 97.5))

    frac_le = sum(1 for m in boot_means if m <= 0.0) / n_resamples
    frac_ge = sum(1 for m in boot_means if m >= 0.0) / n_resamples
    p_value = min(1.0, 2.0 * min(frac_le, frac_ge))

    return {
        "mean_diff": float(mean_diff),
        "ci_low": ci_low,
        "ci_high": ci_high,
        "p_value": float(p_value),
    }


def power_note(detectable_delta: float, n: int) -> str:
    """Return an approximate statistical power note for sample size n and effect delta."""
    if n <= 0 or detectable_delta <= 0:
        return "Insufficient sample size or invalid effect delta for power estimate."
    # Approximate normal z-test power at alpha=0.05 (two-sided, worst-case p=0.5 -> se ~ 1/sqrt(n))
    z_alpha = 1.96
    se = 1.0 / math.sqrt(n)
    z_effect = detectable_delta / se
    power = float(stats.norm.cdf(z_effect - z_alpha))
    return (
        f"At n={n} paired samples (alpha=0.05, two-sided), approximate power to detect "
        f"delta={detectable_delta:.3f} is {power:.1%}."
    )
