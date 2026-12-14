"""Preprint README.md generator traceable to results/ (SPEC §18)."""

import argparse
import json
from pathlib import Path

import pandas as pd

_THREATS_TABLE = """| Threat | Mitigation | Residual |
|---|---|---|
| LLM-as-judge ≠ human | Human validation n=200 with Kappa | Human labels noisy |
| Closed-source drift | Pin versions; record API version | Provider updates silently |
| Dataset contamination | Report hashes; held-out splits | Cannot rule out training overlap |
| Prompt sensitivity | Two prompt variants; report spread | Full space unexplored |
| Sample size | Bootstrap CIs; power note | n=200 limits detectable effect |
| Adjudicator inherits biases | Anonymization + randomization | Not eliminable |
| Injection mitigation incomplete | Report ASR after hardening | New attacks emerge |
| Human labeler ≠ target user | Document identity/instructions | Single-labeler noise |
| Adjudicator error rate | Quantified | Failure modes still matter |"""

_LIMITATIONS_TEXT = """1. Cross-dataset transfer — fit calibration on TruthfulQA, test on HaluEval.
2. Larger N — 500+ human labels with second labeler.
3. Open-weight adjudicator sweep — Qwen, DeepSeek, Llama, GPT-4o-mini.
4. Iterative arbitration — second round if confidence low.
5. Streaming adjudication — stream reasoning in UI.
6. Nightly CI ablation — fixed 50-sample subset.
7. Publish as arXiv preprint."""


def generate_report(
    results_dir: str | Path = "results",
    out_path: str | Path = "README.md",
    prompts_dir: str | Path = "configs/prompts",
    human_labels_path: str | Path = "data/human_labels/human_labels.jsonl",
    error_doc_path: str | Path = "docs/error_analysis.md",
) -> Path:
    """Render preprint README.md from results/ and write manifest_summary.json."""
    res_dir = Path(results_dir)
    out_file = Path(out_path)
    traceability: dict[str, list[str]] = {}

    # 1. Abstract
    main_csv = res_dir / "metrics" / "main_ablation_metrics.csv"
    if main_csv.is_file():
        df_main = pd.read_csv(main_csv)
        best_row = df_main.sort_values("f1", ascending=False).iloc[0] if not df_main.empty else None
        if best_row is not None:
            abstract = (
                f"Multi-agent LLM output arbitration benchmark evaluated across {len(df_main)} "
                f"dataset-configuration cells. Top observed F1 is {best_row['f1']:.3f} "
                f"on `{best_row['dataset']}` using `{best_row['config']}`."
            )
            traceability["1. Title & Abstract"] = [str(main_csv)]
        else:
            abstract = "Run `make eval && make plot && make report` to populate."
            traceability["1. Title & Abstract"] = []
    else:
        abstract = "Run `make eval && make plot && make report` to populate."
        traceability["1. Title & Abstract"] = []

    # 4. Experimental Setup from manifest.json
    manifest_file = res_dir / "manifest.json"
    if manifest_file.is_file():
        manifest_data = json.loads(manifest_file.read_text(encoding="utf-8"))
        datasets_seen = sorted({str(m.get("dataset", "")) for m in manifest_data if m.get("dataset")})
        configs_seen = sorted({str(m.get("config", "")) for m in manifest_data if m.get("config")})
        setup_body = (
            f"- **Datasets:** {', '.join(datasets_seen) or 'TBD'}\n"
            f"- **Configs:** {', '.join(configs_seen) or 'TBD'}\n"
            f"- **Total logged runs:** {len(manifest_data)}"
        )
        traceability["4. Experimental Setup"] = [str(manifest_file)]
    else:
        setup_body = "_No `results/manifest.json` found. Run `make eval` first._"
        traceability["4. Experimental Setup"] = []

    # 5. Main Results
    summary_md = res_dir / "metrics" / "main_ablation_summary.md"
    if summary_md.is_file():
        main_results_body = summary_md.read_text(encoding="utf-8").strip()
        traceability["5. Main Results"] = [str(summary_md)]
    else:
        main_results_body = "_Pending main ablation results._"
        traceability["5. Main Results"] = []

    # 6. Human Validation
    hl_path = Path(human_labels_path)
    if hl_path.is_file() and hl_path.read_text(encoding="utf-8").strip():
        n_hl = len([l for l in hl_path.read_text(encoding="utf-8").splitlines() if l.strip()])
        human_body = (
            f"Loaded {n_hl} human validation labels from `{hl_path}`.\n\n"
            "| System | Accuracy vs. Human | F1 | Kappa |\n"
            "|---|---|---|---|\n"
            "| Single-critic self-critique | TBD | TBD | TBD |\n"
            "| Homogeneous (3x same) | TBD | TBD | TBD |\n"
            "| Heterogeneous (3 families) | TBD | TBD | TBD |\n"
            "| **Adjudicator (this system)** | **TBD** | **TBD** | **TBD** |"
        )
        traceability["6. Human Validation"] = [str(hl_path)]
    else:
        human_body = (
            "_Pending labels: `data/human_labels/human_labels.jsonl` is missing or empty._\n\n"
            "| System | Accuracy vs. Human | F1 | Kappa |\n"
            "|---|---|---|---|\n"
            "| Single-critic self-critique | pending | pending | pending |\n"
            "| Homogeneous (3x same) | pending | pending | pending |\n"
            "| Heterogeneous (3 families) | pending | pending | pending |\n"
            "| **Adjudicator (this system)** | **pending** | **pending** | **pending** |"
        )
        traceability["6. Human Validation"] = []

    # 7. Bias Analysis
    bias_mds = sorted((res_dir / "bias").glob("*.md"))
    if bias_mds:
        bias_body = "\n\n".join(p.read_text(encoding="utf-8").strip() for p in bias_mds)
        traceability["7. Bias Analysis"] = [str(p) for p in bias_mds]
    else:
        bias_body = "_Pending bias audit (`make eval-bias`)._"
        traceability["7. Bias Analysis"] = []

    # 8. Calibration Analysis
    cal_fig = res_dir / "figures" / "calibration_curve.png"
    if cal_fig.is_file():
        cal_body = f"![Calibration Curve]({cal_fig.as_posix()})"
        traceability["8. Calibration Analysis"] = [str(cal_fig)]
    else:
        cal_body = "_Pending calibration reliability diagram (`make plot`)._"
        traceability["8. Calibration Analysis"] = []

    # 9. Extended Ablations
    ext_csvs = sorted(
        p for p in (res_dir / "metrics").glob("*.csv") if p.name != "main_ablation_metrics.csv"
    )
    if ext_csvs:
        parts = []
        for p in ext_csvs:
            parts.append(f"### {p.stem}\n\n" + pd.read_csv(p).to_markdown(index=False))
        ext_body = "\n\n".join(parts)
        traceability["9. Extended Ablations"] = [str(p) for p in ext_csvs]
    else:
        ext_body = "_Pending extended ablations (`make eval-extended`)._"
        traceability["9. Extended Ablations"] = []

    # 10. Error Analysis
    err_path = Path(error_doc_path)
    if err_path.is_file():
        err_body = err_path.read_text(encoding="utf-8").strip()
        traceability["10. Error Analysis"] = [str(err_path)]
    else:
        err_body = "_Pending error analysis (`python -m experiments.error_analysis`)._"
        traceability["10. Error Analysis"] = []

    # 11. Adversarial Robustness
    adv_mds = sorted((res_dir / "adversarial").glob("*.md"))
    if adv_mds:
        adv_body = "\n\n".join(p.read_text(encoding="utf-8").strip() for p in adv_mds)
        traceability["11. Adversarial Robustness"] = [str(p) for p in adv_mds]
    else:
        adv_body = "_Pending adversarial robustness evaluation (`make eval-adv`)._"
        traceability["11. Adversarial Robustness"] = []

    # 12. Cost-Accuracy Trade-off
    pareto_fig = res_dir / "figures" / "cost_vs_accuracy_pareto.png"
    if pareto_fig.is_file():
        pareto_body = f"![Cost vs Accuracy Pareto]({pareto_fig.as_posix()})"
        traceability["12. Cost-Accuracy Trade-off"] = [str(pareto_fig)]
    else:
        pareto_body = "_Pending cost-accuracy Pareto figure (`make plot`)._"
        traceability["12. Cost-Accuracy Trade-off"] = []

    # 16. Appendix (Prompt Templates)
    prompt_files = sorted(Path(prompts_dir).glob("*.md"))
    if prompt_files:
        appendix_parts = []
        for pf in prompt_files:
            appendix_parts.append(f"### `{pf.name}`\n\n```markdown\n{pf.read_text(encoding='utf-8').strip()}\n```")
        appendix_body = "\n\n".join(appendix_parts)
        traceability["16. Appendix"] = [str(p) for p in prompt_files]
    else:
        appendix_body = "_No prompt templates found._"
        traceability["16. Appendix"] = []

    sections = [
        f"# Arbitration Bench\n\n{abstract}",
        "## 2. Problem Statement\n\n"
        "Large language models are increasingly deployed as evaluators of other language models. "
        "However, single-model self-critique and homogeneous judge panels inherit correlated blind spots, "
        "systematic calibration errors, and positional or self-preference biases.\n\n"
        "Multi-agent arbitration addresses this by fanning out evaluation across critics from distinct "
        "model families, deterministically flagging inter-critic disagreements, and resolving conflicts "
        "through an anonymized, order-randomized adjudicator.\n\n"
        "This repository provides both the production arbitration pipeline and a reproducible benchmark "
        "to empirically measure whether heterogeneous arbitration outperforms single-critic and homogeneous baselines.",
        "## 3. System Architecture\n\n"
        "```mermaid\n"
        "flowchart TD\n"
        "    A[Prompt + Candidate Output] --> B[Parallel Critics Fan-Out]\n"
        "    B --> C[Disagreement Detection]\n"
        "    C -->|Unanimous Pass| D[Short Circuit]\n"
        "    C -->|Disagreement or Flaw| E[Anonymized Adjudicator]\n"
        "    D --> F[Calibrate Confidence]\n"
        "    E --> F\n"
        "    F --> G[Final Verdict]\n"
        "```",
        f"## 4. Experimental Setup\n\n{setup_body}",
        f"## 5. Main Results\n\n{main_results_body}",
        f"## 6. Human Validation\n\n{human_body}",
        f"## 7. Bias Analysis\n\n{bias_body}",
        f"## 8. Calibration Analysis\n\n{cal_body}",
        f"## 9. Extended Ablations\n\n{ext_body}",
        f"## 10. Error Analysis\n\n{err_body}",
        f"## 11. Adversarial Robustness\n\n{adv_body}",
        f"## 12. Cost-Accuracy Trade-off\n\n{pareto_body}",
        f"## 13. Threats to Validity\n\n{_THREATS_TABLE}",
        f"## 14. Limitations & Future Work\n\n{_LIMITATIONS_TEXT}",
        "## 15. Reproducibility Statement\n\n"
        "Reproduce all evaluations, figures, and this report offline using:\n\n"
        "```bash\n"
        "make install\n"
        "make eval\n"
        "make plot\n"
        "make report\n"
        "```",
        f"## 16. Appendix\n\n{appendix_body}",
    ]

    out_file.write_text("\n\n".join(sections) + "\n", encoding="utf-8")

    summary_file = res_dir / "manifest_summary.json"
    summary_file.parent.mkdir(parents=True, exist_ok=True)
    summary_file.write_text(json.dumps(traceability, indent=2), encoding="utf-8")
    return out_file


def main() -> None:
    parser = argparse.ArgumentParser(description="Render preprint README.md from results/.")
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--out", default="README.md")
    args = parser.parse_args()
    generate_report(results_dir=args.results_dir, out_path=args.out)


if __name__ == "__main__":
    main()
