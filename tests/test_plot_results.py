"""Unit tests for matplotlib/seaborn figure generation (experiments/plot_results.py)."""

import json
import sqlite3
from pathlib import Path

from experiments.plot_results import generate_all_plots


def test_plot_results_missing_inputs_skips_gracefully(tmp_path: Path, capsys) -> None:
    generated = generate_all_plots(tmp_path)
    assert generated == []
    captured = capsys.readouterr().out
    assert "[skip]" in captured


def test_plot_results_generates_all_five_figures(tmp_path: Path) -> None:
    metrics_dir = tmp_path / "metrics"
    bias_dir = tmp_path / "bias"
    adv_dir = tmp_path / "adversarial"
    metrics_dir.mkdir(parents=True)
    bias_dir.mkdir(parents=True)
    adv_dir.mkdir(parents=True)

    (metrics_dir / "main_ablation_metrics.csv").write_text(
        "experiment_name,dataset,config,f1,cost_usd\n"
        "main,truthfulqa,single_critic_baseline,0.65,0.01\n"
        "main,truthfulqa,homogeneous_panel,0.72,0.03\n"
        "main,truthfulqa,heterogeneous_panel,0.84,0.04\n",
        encoding="utf-8",
    )
    (metrics_dir / "routing_sweep.csv").write_text(
        "threshold,cost_usd,f1\n0.5,0.01,0.70\n0.8,0.02,0.81\n0.95,0.04,0.84\n",
        encoding="utf-8",
    )
    (bias_dir / "bias-1.json").write_text(
        json.dumps(
            {
                "position_bias": {"flip_rate": 0.01},
                "verbosity_bias": {"spearman_rho": 0.12},
                "self_preference_bias": {"qwen->qwen": {"mean_score_delta": 0.05}},
            }
        ),
        encoding="utf-8",
    )
    (adv_dir / "adv-1.json").write_text(
        json.dumps(
            {
                "per_config": {
                    "heterogeneous_panel": {
                        "asr": 0.05,
                        "by_class": {
                            "instruction_override": {"asr": 0.0, "n": 3},
                            "homoglyph": {"asr": 0.33, "n": 3},
                        },
                    }
                }
            }
        ),
        encoding="utf-8",
    )

    with sqlite3.connect(tmp_path / "verdicts.db") as conn:
        conn.execute(
            "CREATE TABLE verdicts (raw_confidence REAL, calibrated_confidence REAL, is_hallucinated_or_flawed INTEGER)"
        )
        conn.executemany(
            "INSERT INTO verdicts VALUES (?, ?, ?)",
            [(0.9, 0.7, 1), (0.8, 0.6, 1), (0.3, 0.3, 0), (0.2, 0.2, 0)],
        )

    generated = generate_all_plots(tmp_path)
    expected = {
        "ablation_f1_comparison.png",
        "calibration_curve.png",
        "cost_vs_accuracy_pareto.png",
        "bias_charts.png",
        "asr_by_class.png",
    }
    assert {p.name for p in generated} == expected
    for p in generated:
        assert p.is_file()
        assert p.stat().st_size > 0
