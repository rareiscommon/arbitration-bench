"""Populate Table 1 in paper/main.tex and build flat arXiv/Zenodo upload zip."""
import csv
import shutil
import zipfile
from pathlib import Path

csv_path = Path("results/metrics/main_ablation_metrics.csv")
tex_path = Path("paper/main.tex")

if not csv_path.exists():
    raise SystemExit("main_ablation_metrics.csv not found yet.")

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
        f"\\textbf{{{float(r['f1']):.3f}}} & {float(r['roc_auc']):.3f} & {float(r['accuracy']):.3f} & "
        f"{float(r['ece']):.3f} & {float(r['brier']):.3f} & {float(r['disagreement_freq']):.2f} \\\\"
    )

tex = tex_path.read_text(encoding="utf-8")
placeholder = "%% TABLE_ROWS_PLACEHOLDER %%"
if placeholder in tex:
    tex = tex.replace(placeholder, "\n".join(latex_lines))
    tex_path.write_text(tex, encoding="utf-8")
    print(f"Populated {len(rows)} rows into {tex_path}")
else:
    print("Placeholder already populated.")

bundle_dir = Path("paper/arxiv_bundle")
bundle_dir.mkdir(parents=True, exist_ok=True)
flat_tex = tex.replace("../results/figures/", "")
(bundle_dir / "main.tex").write_text(flat_tex, encoding="utf-8")
shutil.copy2("paper/references.bib", bundle_dir / "references.bib")
for fig in Path("results/figures").glob("*.png"):
    shutil.copy2(fig, bundle_dir / fig.name)

zip_path = Path("paper/arbitration-bench-arxiv.zip")
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for item in sorted(bundle_dir.iterdir()):
        zf.write(item, arcname=item.name)
print(f"Built flat upload bundle: {zip_path} ({zip_path.stat().st_size} bytes)")
