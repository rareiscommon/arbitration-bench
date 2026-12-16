"""Populate Table 1 in paper/main.tex from results/metrics/main_ablation_metrics.csv."""
import csv
from pathlib import Path

csv_path = Path("results/metrics/main_ablation_metrics.csv")
tex_path = Path("paper/main.tex")

if not csv_path.exists():
    raise SystemExit("main_ablation_metrics.csv not found yet—wait for run_clean_eval.sh to finish.")

rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
latex_lines = []
last_ds = None
for r in rows:
    ds = r["dataset"].replace("_", "\\_")
    cfg = r["config"].replace("_", "\\_")
    if last_ds is not None and ds != last_ds:
        latex_lines.append("\\midrule")
    last_ds = ds
    latex_lines.append(
        f"{ds} & {cfg} & {float(r['precision']):.3f} & {float(r['recall']):.3f} & "
        f"\\textbf{{{float(r['f1']):.3f}}} & {float(r['accuracy']):.3f} & "
        f"{float(r['ece']):.3f} & {float(r['brier']):.3f} & {float(r['disagreement_freq']):.2f} \\\\"
    )

tex = tex_path.read_text(encoding="utf-8")
placeholder = "%% TABLE_ROWS_PLACEHOLDER %%"
assert placeholder in tex, "Placeholder already replaced or missing."
tex_path.write_text(tex.replace(placeholder, "\n".join(latex_lines)), encoding="utf-8")
print(f"Populated {len(rows)} rows into {tex_path}")
