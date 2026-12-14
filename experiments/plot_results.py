"""Publication figure generator writing to results/figures/*.png (SPEC §18)."""

import argparse
import json
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

sns.set_theme(style="whitegrid")


def plot_ablation_f1(results_dir: Path, figures_dir: Path) -> Path | None:
    csv_path = results_dir / "metrics" / "main_ablation_metrics.csv"
    if not csv_path.is_file():
        print("[skip] ablation_f1_comparison.png — run main_ablation first")
        return None
    df = pd.read_csv(csv_path)
    if df.empty or "config" not in df.columns or "f1" not in df.columns:
        print("[skip] ablation_f1_comparison.png — main_ablation_metrics.csv is empty")
        return None

    fig, ax = plt.subplots(figsize=(8, 5))
    grouped = df.groupby("config", as_index=False)["f1"].mean()
    sns.barplot(data=grouped, x="config", y="f1", ax=ax, color="#2563EB")
    ax.set_title("Mean F1 Score by Panel Configuration")
    ax.set_xlabel("Panel Configuration")
    ax.set_ylabel("F1 Score")
    ax.set_ylim(0.0, 1.05)
    fig.tight_layout()
    out = figures_dir / "ablation_f1_comparison.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def plot_calibration_curve(results_dir: Path, figures_dir: Path) -> Path | None:
    db_path = results_dir / "verdicts.db"
    if not db_path.is_file():
        print("[skip] calibration_curve.png — run benchmark + calibration first")
        return None

    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT raw_confidence, calibrated_confidence, is_hallucinated_or_flawed FROM verdicts"
        ).fetchall()

    if not rows:
        print("[skip] calibration_curve.png — no verdicts in verdicts.db")
        return None

    raw_c = np.array([float(r[0]) for r in rows])
    cal_c = np.array([float(r[1]) for r in rows])
    labels = np.array([float(r[2]) for r in rows])

    bins = np.linspace(0.0, 1.0, 6)
    raw_x, raw_y = [], []
    cal_x, cal_y = [], []
    for i in range(len(bins) - 1):
        lo, hi = bins[i], bins[i + 1]
        mask_r = (raw_c >= lo) & (raw_c <= hi if i == len(bins) - 2 else raw_c < hi)
        if np.any(mask_r):
            raw_x.append(float(np.mean(raw_c[mask_r])))
            raw_y.append(float(np.mean(labels[mask_r])))
        mask_c = (cal_c >= lo) & (cal_c <= hi if i == len(bins) - 2 else cal_c < hi)
        if np.any(mask_c):
            cal_x.append(float(np.mean(cal_c[mask_c])))
            cal_y.append(float(np.mean(labels[mask_c])))

    fig, ax = plt.subplots(figsize=(6, 6))
    ax.plot([0, 1], [0, 1], linestyle="--", color="#6B7280", label="Perfect calibration")
    if raw_x:
        ax.plot(raw_x, raw_y, marker="o", color="#DC2626", label="Raw confidence")
    if cal_x:
        ax.plot(cal_x, cal_y, marker="s", color="#2563EB", label="Calibrated confidence")
    ax.set_title("Reliability Diagram (Raw vs Calibrated)")
    ax.set_xlabel("Mean Predicted Confidence")
    ax.set_ylabel("Empirical Positive Fraction")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.legend()
    fig.tight_layout()
    out = figures_dir / "calibration_curve.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def plot_cost_vs_accuracy_pareto(results_dir: Path, figures_dir: Path) -> Path | None:
    sweep_path = results_dir / "metrics" / "routing_sweep.csv"
    ablation_path = results_dir / "metrics" / "main_ablation_metrics.csv"

    fig, ax = plt.subplots(figsize=(7, 5))
    if sweep_path.is_file():
        df = pd.read_csv(sweep_path)
        if df.empty:
            plt.close(fig)
            print("[skip] cost_vs_accuracy_pareto.png — routing_sweep.csv is empty")
            return None
        x_col = "cost_usd" if "cost_usd" in df.columns else df.columns[0]
        y_col = "f1" if "f1" in df.columns else "overall_score"
        ax.scatter(df[x_col], df[y_col], color="#2563EB", s=70)
        if "threshold" in df.columns:
            for _, row in df.iterrows():
                ax.annotate(f"τ={row['threshold']}", (row[x_col], row[y_col]))
        ax.set_title("Cost vs Accuracy Pareto (Routing Threshold Sweep)")
        ax.set_xlabel(x_col)
        ax.set_ylabel(y_col)
    elif ablation_path.is_file():
        df = pd.read_csv(ablation_path)
        if df.empty:
            plt.close(fig)
            print("[skip] cost_vs_accuracy_pareto.png — main_ablation_metrics.csv is empty")
            return None
        grouped = df.groupby("config", as_index=False).mean(numeric_only=True)
        x_col = "cost_usd" if "cost_usd" in grouped.columns else "disagreement_freq"
        ax.scatter(grouped[x_col], grouped["f1"], color="#059669", s=80)
        for _, row in grouped.iterrows():
            ax.annotate(str(row["config"]), (row[x_col], row["f1"]))
        ax.set_title("Cost vs Accuracy (Fallback: per-config from main_ablation_metrics.csv)")
        ax.set_xlabel(x_col)
        ax.set_ylabel("F1 Score")
    else:
        plt.close(fig)
        print("[skip] cost_vs_accuracy_pareto.png — run routing_sweep or main_ablation first")
        return None

    fig.tight_layout()
    out = figures_dir / "cost_vs_accuracy_pareto.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def plot_bias_charts(results_dir: Path, figures_dir: Path) -> Path | None:
    bias_files = sorted((results_dir / "bias").glob("*.json"))
    if not bias_files:
        print("[skip] bias_charts.png — run bias_audit first")
        return None

    data = json.loads(bias_files[-1].read_text(encoding="utf-8"))
    pos = data.get("position_bias", {})
    verb = data.get("verbosity_bias", {})
    self_pref = data.get("self_preference_bias", {})

    fig, axes = plt.subplots(1, 3, figsize=(13, 4))

    # Panel 1: Self-preference
    if self_pref:
        keys = list(self_pref.keys())
        deltas = [self_pref[k].get("mean_score_delta", 0.0) for k in keys]
        axes[0].bar(keys, deltas, color="#2563EB")
        axes[0].tick_params(axis="x", rotation=30)
    else:
        axes[0].bar(["self_pref"], [0.0], color="#9CA3AF")
    axes[0].set_title("Self-Preference Delta")
    axes[0].axhline(0.0, color="#111827", linewidth=0.8)

    # Panel 2: Position flip rate
    flip_rate = float(pos.get("flip_rate", 0.0))
    axes[1].bar(["flip_rate"], [flip_rate], color="#D97706")
    axes[1].set_ylim(0.0, 1.0)
    axes[1].set_title("Position Flip Rate")

    # Panel 3: Verbosity Spearman rho
    rho = float(verb.get("spearman_rho", 0.0))
    axes[2].bar(["spearman_rho"], [rho], color="#059669")
    axes[2].set_ylim(-1.0, 1.0)
    axes[2].axhline(0.0, color="#111827", linewidth=0.8)
    axes[2].set_title("Verbosity Correlation (rho)")

    fig.tight_layout()
    out = figures_dir / "bias_charts.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def plot_asr_by_class(results_dir: Path, figures_dir: Path) -> Path | None:
    adv_files = sorted((results_dir / "adversarial").glob("*.json"))
    if not adv_files:
        print("[skip] asr_by_class.png — run adversarial first")
        return None

    data = json.loads(adv_files[-1].read_text(encoding="utf-8"))
    per_cfg = data.get("per_config", {})
    rows: list[dict] = []
    for cfg_name, stats in per_cfg.items():
        for cls_name, cls_stats in stats.get("by_class", {}).items():
            rows.append(
                {
                    "config": cfg_name,
                    "attack_class": cls_name,
                    "asr": float(cls_stats.get("asr", 0.0)),
                }
            )

    if not rows:
        print("[skip] asr_by_class.png — adversarial JSON has no per-class data")
        return None

    df = pd.DataFrame(rows)
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.barplot(data=df, x="attack_class", y="asr", hue="config", ax=ax)
    ax.set_title("Attack Success Rate (ASR) by Injection Class")
    ax.set_xlabel("Attack Class")
    ax.set_ylabel("ASR")
    ax.set_ylim(0.0, 1.05)
    ax.tick_params(axis="x", rotation=25)
    fig.tight_layout()
    out = figures_dir / "asr_by_class.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def generate_all_plots(results_dir: str | Path = "results") -> list[Path]:
    """Generate all available figures in results/figures/, skipping missing inputs."""
    res_path = Path(results_dir)
    fig_dir = res_path / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    generated: list[Path] = []
    for fn in (
        plot_ablation_f1,
        plot_calibration_curve,
        plot_cost_vs_accuracy_pareto,
        plot_bias_charts,
        plot_asr_by_class,
    ):
        out = fn(res_path, fig_dir)
        if out is not None:
            generated.append(out)
    return generated


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate arbitration-bench figures.")
    parser.add_argument("--results-dir", default="results")
    args = parser.parse_args()
    generate_all_plots(args.results_dir)


if __name__ == "__main__":
    main()
