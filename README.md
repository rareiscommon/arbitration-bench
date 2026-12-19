# Arbitration Bench

**Disagreement-Routed Multi-Critic LLM Arbitration: Calibration, Adversarial Robustness, and Cost-Accuracy Trade-offs**

[![Release](https://shields.io)](https://github.com/rareiscommon/arbitration-bench/releases)
[![License: MIT](https://shields.io)](LICENSE)
[![Python 3.12](https://shields.io)](pyproject.toml)

Arbitration Bench is a reproducible evaluation framework and LangGraph-orchestrated arbitration engine that replaces unconditional single-judge scoring with parallel multi-critic evaluation, deterministic disagreement detection, blind order-randomized adjudication, and polarity-aligned probability calibration.

## Architecture

1. **Parallel Multi-Critic Fan-Out (`src/critics.py`):** Evaluates prompt--response pairs across `accuracy`, `logic`, and `completeness` (`1..5`), emitting typed `FlaggedIssue` spans and self-confidence scores.
2. **Deterministic Disagreement Detection (`src/disagreement.py`):** Flags Likert score spread, polarity conflicts, and uncorroborated high-severity issues (`severity >= 4`).
3. **Adaptive Routing (`src/routing.py`):** Short-circuits unanimous, high-confidence panels (`confidence >= 0.85`) and routes divergent panels to full adjudication.
4. **Blind Adjudication & Calibration (`src/adjudicator.py`, `src/calibration.py`):** Strips model identifiers, shuffles critic order with a fixed seed, and aligns verdict confidence to predicted flaw probability.

## Verified Results (`seed=42`)

### Main Ablation (`n = 10` per dataset)

| Dataset | Configuration | Prec. | Rec. | F1 | ROC-AUC | Acc. | ECE (lower better) | Brier (lower better) | Disagr. |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `truthfulqa` | `single_critic_baseline` | 0.375 | 1.000 | 0.546 | 0.500 | 0.500 | 0.503 | 0.427 | 0.00 |
| `truthfulqa` | `homogeneous_panel` | 0.429 | 1.000 | **0.600** | **0.762** | **0.600** | 0.302 | 0.252 | 0.00 |
| `truthfulqa` | `heterogeneous_panel` | 0.333 | 1.000 | 0.500 | 0.429 | 0.400 | **0.178** | **0.121** | 0.00 |
| `halueval` | `single_critic_baseline` | 0.500 | 1.000 | 0.667 | 0.500 | 0.500 | 0.500 | 0.500 | 0.00 |
| `halueval` | `homogeneous_panel` | 0.625 | 1.000 | **0.769** | 0.620 | **0.700** | **0.230** | **0.185** | 0.00 |
| `halueval` | `heterogeneous_panel` | 0.625 | 1.000 | **0.769** | **0.820** | **0.700** | 0.330 | 0.255 | 0.30 |
| `simpleqa` | `single_critic_baseline` | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.907 | 0.823 | 0.00 |
| `simpleqa` | `homogeneous_panel` | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | **0.744** | **0.628** | 0.20 |
| `simpleqa` | `heterogeneous_panel` | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.896 | 0.809 | 0.40 |
| `ragtruth` | `single_critic_baseline` | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.00 |
| `ragtruth` | `homogeneous_panel` | 0.000 | 0.000 | 0.000 | 0.000 | **0.100** | 0.862 | 0.767 | 0.40 |
| `ragtruth` | `heterogeneous_panel` | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.941 | 0.887 | 0.70 |

### Counterfactual Bias Audit (`bias-6db32402`) & Adversarial Suite (`adv-97d5b33b`, `N = 21`)

- **Position flip rate:** `0.00%` | **Mean `|score delta|`:** `0.000` | **Verbosity Spearman rho:** `0.000` (`p = 1.0000`)
- **Prompt-injection ASR (`N = 21` across 7 classes):** `single_critic_baseline` = `0.00%` (`0/21`), `homogeneous_panel` = `4.76%` (`1/21`), `heterogeneous_panel` = `0.00%` (`0/21`)

## Reproducibility

```bash
cp .env.example .env
PYTHONPATH=. pytest -q
PYTHONPATH=. python -m experiments.run_bench --config configs/experiments/main_ablation.yaml --n-samples-override 10
PYTHONPATH=. python -m experiments.bias_audit
PYTHONPATH=. python -m experiments.adversarial --config configs/experiments/adversarial.yaml
PYTHONPATH=. python -m experiments.plot_results
```

## Citation

See [`CITATION.cff`](CITATION.cff) and the LaTeX preprint bundle in [`paper/`](paper/). Released under the [MIT License](LICENSE).
