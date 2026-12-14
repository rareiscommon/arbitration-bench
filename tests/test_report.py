"""Unit tests for preprint README.md generator (experiments/report.py)."""

import json
from pathlib import Path

from experiments.report import generate_report


def test_report_renders_all_16_sections_and_manifest_summary(tmp_path: Path) -> None:
    res_dir = tmp_path / "results"
    (res_dir / "metrics").mkdir(parents=True)
    (res_dir / "bias").mkdir(parents=True)
    (res_dir / "adversarial").mkdir(parents=True)
    (res_dir / "figures").mkdir(parents=True)

    (res_dir / "manifest.json").write_text(
        json.dumps([{"dataset": "truthfulqa", "config": "configs/heterogeneous.yaml"}]),
        encoding="utf-8",
    )
    (res_dir / "metrics" / "main_ablation_metrics.csv").write_text(
        "experiment_name,dataset,config,f1\nmain,truthfulqa,heterogeneous_panel,0.85\n",
        encoding="utf-8",
    )
    (res_dir / "metrics" / "main_ablation_summary.md").write_text(
        "| dataset | config | f1 |\n| --- | --- | --- |\n| truthfulqa | heterogeneous_panel | 0.85 |\n",
        encoding="utf-8",
    )

    out_readme = tmp_path / "README.md"
    generate_report(
        results_dir=res_dir,
        out_path=out_readme,
        prompts_dir="configs/prompts",
        human_labels_path=tmp_path / "missing_human.jsonl",
        error_doc_path=tmp_path / "missing_error.md",
    )

    text = out_readme.read_text(encoding="utf-8")
    for sec in (
        "# Arbitration Bench",
        "## 2. Problem Statement",
        "## 3. System Architecture",
        "## 4. Experimental Setup",
        "## 5. Main Results",
        "## 6. Human Validation",
        "## 7. Bias Analysis",
        "## 8. Calibration Analysis",
        "## 9. Extended Ablations",
        "## 10. Error Analysis",
        "## 11. Adversarial Robustness",
        "## 12. Cost-Accuracy Trade-off",
        "## 13. Threats to Validity",
        "## 14. Limitations & Future Work",
        "## 15. Reproducibility Statement",
        "## 16. Appendix",
    ):
        assert sec in text, f"Missing section: {sec}"

    summary_json = res_dir / "manifest_summary.json"
    assert summary_json.is_file()
    summary = json.loads(summary_json.read_text(encoding="utf-8"))
    assert "5. Main Results" in summary
