"""Unit tests for Turn 1 passthrough and Turn 3 calibration fitters."""

import pytest

from experiments.metrics import ece
from src.calibration import (
    apply_corrector,
    calibrate,
    fit_isotonic,
    fit_temperature,
    split_calibration,
)


@pytest.mark.parametrize("value", [0.0, 0.25, 0.5, 0.85, 1.0])
def test_calibrate_passthrough_valid_range(value: float) -> None:
    assert calibrate(value) == value


@pytest.mark.parametrize("bad_value", [-0.01, -1.0, 1.01, 2.5, True])
def test_calibrate_rejects_out_of_range_or_bool(bad_value: float | bool) -> None:
    with pytest.raises(ValueError):
        calibrate(bad_value)  # type: ignore[arg-type]


def test_fit_temperature_reduces_ece_on_overconfident_data() -> None:
    # Overconfident predictions across 2 confidence levels:
    #   0.95 group: 13/20 = 0.65 accuracy (gap 0.30)
    #   0.90 group: 12/20 = 0.60 accuracy (gap 0.30)
    # Use n_bins=2 (one equal-frequency bin per confidence group) so tied
    # confidences are not split across unshuffled True/False blocks.
    confs = [0.95] * 20 + [0.90] * 20
    labels = ([True] * 13 + [False] * 7) + ([True] * 12 + [False] * 8)

    raw_ece = ece(confs, labels, n_bins=2)  # (0.30 + 0.30) / 2 = 0.3000
    corrector = fit_temperature(confs, labels)
    assert corrector["method"] == "temperature"
    assert corrector["T"] > 1.0

    calibrated = apply_corrector(confs, corrector)
    cal_ece = ece(calibrated, labels, n_bins=2)  # ~0.0074
    assert cal_ece < raw_ece


def test_temperature_scaling_t_moves_away_from_one() -> None:
    # Fixture:
    #   logit(0.90) = 2.1972, logit(0.95) = 2.9444
    #   MLE T minimizing NLL is ~4.981 (NLL drops from 1.0330 to 0.6603):
    #     sigmoid(2.1972 / 4.981) = 0.6085 (vs 0.60 true rate)
    #     sigmoid(2.9444 / 4.981) = 0.6436 (vs 0.65 true rate)
    #   raw_ece (n_bins=2) = 0.3000; cal_ece (n_bins=2) = 0.0074 (< 0.24 = 0.8 * raw_ece)
    confs = [0.95] * 20 + [0.90] * 20
    labels = ([True] * 13 + [False] * 7) + ([True] * 12 + [False] * 8)

    raw_ece = ece(confs, labels, n_bins=2)
    corrector = fit_temperature(confs, labels)
    assert corrector["T"] > 1.2

    calibrated = apply_corrector(confs, corrector)
    cal_ece = ece(calibrated, labels, n_bins=2)
    assert cal_ece < raw_ece * 0.8


def test_isotonic_reduces_ece_on_monotone_data() -> None:
    # Monotone but systematically overconfident probabilities:
    #   [0.50..0.60] -> all False (0% accuracy, raw mean ~0.55)
    #   [0.80..0.90] -> 3/5 True  (60% accuracy, raw mean ~0.85)
    confs = [0.50, 0.52, 0.55, 0.58, 0.60, 0.80, 0.82, 0.85, 0.88, 0.90]
    labels = [False, False, False, False, False, True, False, True, False, True]

    raw_ece = ece(confs, labels, n_bins=2)
    iso = fit_isotonic(confs, labels)
    calibrated = apply_corrector(confs, iso)
    cal_ece = ece(calibrated, labels, n_bins=2)
    assert cal_ece < raw_ece


def test_fit_isotonic_monotone_and_split_calibration() -> None:
    confs = [0.1, 0.2, 0.3, 0.4, 0.6, 0.7, 0.8, 0.9]
    labels = [False, False, False, False, True, True, True, True]

    iso = fit_isotonic(confs, labels)
    assert iso["method"] == "isotonic"
    mapped = apply_corrector(confs, iso)
    assert all(mapped[i] <= mapped[i + 1] for i in range(len(mapped) - 1))

    rows = [{"id": i, "ground_truth_label": "flawed" if i % 2 == 0 else "valid"} for i in range(20)]
    eval_split, calib_split = split_calibration(rows, calib_frac=0.2, seed=42)
    assert len(eval_split) + len(calib_split) == len(rows)
    assert len(calib_split) == 4
