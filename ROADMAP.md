# Roadmap & Future Improvements

Planned extensions beyond the `v1.0.0` preprint baseline (`seed=42`):

## 1. Evaluation Scale & Statistical Power
- Run full `n = 200` SHA-256 pinned splits across `TruthfulQA`, `HaluEval`, `SimpleQA`, and `RAGTruth`.
- Add 1,000-resample paired bootstrap 95% confidence intervals and McNemar's test tables directly to `paper/main.tex`.
- Expand panel size ablations (`K = 3, 5, 7`) using `configs/experiments/n_critics.yaml` and `configs/experiments/diversity.yaml`.

## 2. Retrieval-Grounded Critics for Zero-F1 Splits
- Attach live retrieval evidence to critic prompts on `SimpleQA` and `RAGTruth` to address closed-book factual blind spots observed in `v1.0.0`.
- Evaluate hybrid lexical + dense evidence verification before rubric scoring.

## 3. Adaptive Adversarial Testing
- Extend the 21-case static prompt-injection suite (`adv-97d5b33b`) with multi-turn adaptive payloads and indirect injection inside retrieved passages.
- Benchmark schema-constrained decoding against delimiter-escape and collusion-mimicry attacks.

## 4. Human Validation & Calibration
- Complete human annotation batches via `experiments/human_validation.py` and report inter-annotator agreement (Cohen's kappa and Krippendorff's alpha) against panel verdicts.
- Fit out-of-fold temperature and Platt scaling parameters per dataset in `src/calibration.py`.
