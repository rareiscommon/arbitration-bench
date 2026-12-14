"""Confidence calibration fitters and runtime calibrator (SPEC §12)."""

import math
import random
from collections import defaultdict

import numpy as np
from scipy.optimize import minimize_scalar
from sklearn.isotonic import IsotonicRegression

_EPS = 1e-6


def _clip_prob(p: float) -> float:
    return min(1.0 - _EPS, max(_EPS, float(p)))


def _logit(p: float) -> float:
    pc = _clip_prob(p)
    return math.log(pc / (1.0 - pc))


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def calibrate(raw_confidence: float, corrector: dict | None = None) -> float:
    """Calibrate raw confidence using an optional fitted corrector."""
    if not isinstance(raw_confidence, (int, float)) or isinstance(raw_confidence, bool):
        raise ValueError(f"raw_confidence must be a float, got {type(raw_confidence).__name__}")
    if not (0.0 <= raw_confidence <= 1.0):
        raise ValueError(f"raw_confidence must be in [0.0, 1.0], got {raw_confidence}")

    if corrector is None:
        return float(raw_confidence)

    method = corrector.get("method")
    if method == "temperature":
        temp = float(corrector["T"])
        if temp <= 0.0:
            raise ValueError(f"Temperature T must be > 0, got {temp}")
        return _sigmoid(_logit(float(raw_confidence)) / temp)

    if method == "isotonic":
        x_knots = corrector["x"]
        y_knots = corrector["y"]
        val = float(np.interp(float(raw_confidence), x_knots, y_knots))
        return min(1.0, max(0.0, val))

    raise ValueError(f"Unknown calibration method: {method!r}")


def fit_temperature(
    raw_confidences: list[float],
    labels: list[bool],
    max_iter: int = 200,
) -> dict:
    """Fit scalar temperature T minimizing negative log-likelihood."""
    if len(raw_confidences) != len(labels) or not raw_confidences:
        raise ValueError("raw_confidences and labels must be non-empty and equal length")

    logits = [_logit(p) for p in raw_confidences]
    targets = [1.0 if y else 0.0 for y in labels]

    def _nll(temp: float) -> float:
        total = 0.0
        for lg, y in zip(logits, targets):
            prob = _clip_prob(_sigmoid(lg / temp))
            total -= y * math.log(prob) + (1.0 - y) * math.log(1.0 - prob)
        return total / len(targets)

    result = minimize_scalar(
        _nll,
        bounds=(0.05, 10.0),
        method="bounded",
        options={"maxiter": max_iter},
    )
    return {"method": "temperature", "T": float(result.x)}


def fit_isotonic(raw_confidences: list[float], labels: list[bool]) -> dict:
    """Fit an isotonic regression calibrator and return serializable knots."""
    if len(raw_confidences) != len(labels) or not raw_confidences:
        raise ValueError("raw_confidences and labels must be non-empty and equal length")

    iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip")
    iso.fit(
        np.asarray(raw_confidences, dtype=float),
        np.asarray([1.0 if y else 0.0 for y in labels], dtype=float),
    )
    return {
        "method": "isotonic",
        "x": [float(v) for v in iso.X_thresholds_],
        "y": [float(v) for v in iso.y_thresholds_],
    }


def apply_corrector(raw_confidences: list[float], corrector: dict) -> list[float]:
    """Apply a fitted corrector to a list of raw confidences."""
    return [calibrate(c, corrector) for c in raw_confidences]


def split_calibration(
    labels: list[dict],
    calib_frac: float = 0.2,
    seed: int = 42,
) -> tuple[list[dict], list[dict]]:
    """Stratified split into (eval_split, calib_split) by ground_truth_label."""
    if not (0.0 < calib_frac < 1.0):
        raise ValueError(f"calib_frac must be in (0, 1), got {calib_frac}")

    rng = random.Random(seed)
    strata: dict[str, list[dict]] = defaultdict(list)
    for row in labels:
        key = str(row.get("ground_truth_label", row.get("human_flawed", "unknown")))
        strata[key].append(row)

    eval_split: list[dict] = []
    calib_split: list[dict] = []
    for key in sorted(strata.keys()):
        bucket = list(strata[key])
        rng.shuffle(bucket)
        n_calib = max(1, int(round(len(bucket) * calib_frac))) if len(bucket) > 1 else 0
        calib_split.extend(bucket[:n_calib])
        eval_split.extend(bucket[n_calib:])

    rng.shuffle(eval_split)
    rng.shuffle(calib_split)
    return eval_split, calib_split
