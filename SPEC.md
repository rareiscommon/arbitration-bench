---
tags: [arbitration-bench, ai-research, masters-thesis]
created: 2026-12-11
project: arbitration-bench
---

# Multi-Agent LLM Output Arbitration & Evaluation Benchmark

> **Precedence:** Where any library version, linter, formatter, or environment convention in this document differs from `tech_stack.md`, the local `tech_stack.md` takes precedence. This SPEC governs *architecture and research design*; `tech_stack.md` governs *versions and tooling*.

**A reproducible multi-agent evaluation system that audits LLM-generated outputs for factual accuracy, logical consistency, and completeness — resolves inter-model disagreements into a calibrated, evidence-backed verdict — and empirically measures whether heterogeneous arbitration beats single-model self-critique and homogeneous voting.**

---

## 1. Abstract & Framing

Large language models are increasingly deployed as evaluators of other language models. Yet the dominant pattern — a single model critiquing another, or a model critiquing itself — inherits the same blind spots, calibration errors, and biases as the generator. Multi-agent arbitration, where several critics from *different model families* independently evaluate an output and an adjudicator resolves their disagreements, is a promising countermeasure — but its actual benefit is rarely measured in public artifacts.

This project builds that system and, more importantly, **measures it**. It implements a parallel multi-critic architecture with a de-biased adjudicator, then runs controlled ablation experiments against labeled benchmarks and a human validation set to answer: *does heterogeneous arbitration actually beat single-model self-critique and homogeneous voting — and under what conditions?*

The deliverable is a **reproducible benchmark, an audited evaluator, and a preprint-style writeup** — not another LLM wrapper.

---

## 2. Research Questions

| ID | Question | Answered by |
|----|----------|-------------|
| **RQ1** | Does heterogeneous multi-critic arbitration outperform single-model self-critique and homogeneous voting on hallucination/quality detection? | Main ablation (Phase 10) |
| **RQ2** | Is the adjudicator adding value over simple aggregation (voting, mean-score, max-score)? | Adjudicator-vs-voting ablation (Phase 13) |
| **RQ3** | Is the gain from *diversity* (different model families) or *count* (more critics)? | N-critics × Diversity ablation (Phase 13) |
| **RQ4** | How biased is the adjudicator (self-preference, position, verbosity), and does anonymization + randomization mitigate it? | Bias audit (Phase 11) |
| **RQ5** | How well-calibrated is the final confidence, and can it be corrected? | Calibration analysis (Phase 12) |
| **RQ6** | What are the system's failure modes, and how often does the adjudicator overrule a *correct* critic? | Error analysis (Phase 14) |
| **RQ7** | Is the system robust to prompt injection in the candidate output? | Adversarial suite (Phase 15) |
| **RQ8** | Can confidence-gated routing recover most of the accuracy at a fraction of the cost? | Cost-accuracy curve (Phase 16) |

---

## 3. Tech Stack

| Component | Tool / Library | Rationale |
|---|---|---|
| Language | Python 3.11+ | Ecosystem standard |
| Orchestration | LangGraph | Parallel fan-out/fan-in state graphs |
| Provider abstraction | LiteLLM | Unified OpenAI-compatible client; YAML-driven swap |
| Structured output | Pydantic v2 + `instructor` | Schema-enforced extraction with retries |
| Local models | Ollama (`qwen2.5`, `llama3.1`, `deepseek-r1`) | Offline reproducibility |
| Storage | SQLite (verdicts) + JSONL (traces) | Structured queries + audit log |
| Serving | FastAPI | Async API |
| Visualization | Streamlit | Verdict explorer |
| Metrics | pandas, numpy, scikit-learn, scipy | Evaluation toolkit |
| Stats | `statsmodels`, `scipy.stats` | Bootstrap, McNemar |
| Plots | matplotlib, seaborn | Publication figures |
| Packaging | Docker Compose + Makefile | Reproducibility |
| Testing | pytest | Unit tests |

**Hard constraints:** no hardcoded model names or keys (YAML + env vars); deterministic seeds recorded in every trace; every LLM call logged with prompt, output, tokens, latency, seed; `make eval` reproduces every figure.

---

## 4. Repository Structure

```
arbitration-bench/
├── configs/
│   ├── heterogeneous.yaml
│   ├── homogeneous.yaml
│   ├── single_critic.yaml
│   ├── adjudicator.yaml
│   ├── prompts/
│   │   ├── critic_v1.md
│   │   ├── critic_v2.md
│   │   ├── adjudicator_v1.md
│   │   └── short_circuit.md
│   └── experiments/
│       ├── main_ablation.yaml
│       ├── n_critics.yaml
│       ├── diversity.yaml
│       ├── adjudicator_vs_voting.yaml
│       ├── temperature_sweep.yaml
│       └── adversarial.yaml
├── src/
│   ├── schemas.py
│   ├── providers.py
│   ├── critics.py
│   ├── disagreement.py
│   ├── adjudicator.py
│   ├── calibration.py
│   ├── aggregation.py
│   ├── routing.py
│   ├── graph.py
│   ├── storage.py
│   ├── config.py
│   ├── tracing.py
│   ├── storage_schema.sql
│   └── api.py
├── experiments/
│   ├── dataset_loader.py
│   ├── human_validation.py
│   ├── run_bench.py
│   ├── metrics.py
│   ├── stats.py
│   ├── bias_audit.py
│   ├── error_analysis.py
│   ├── adversarial.py
│   ├── plot_results.py
│   └── report.py
├── ui/
├── data/
├── results/
├── tests/
├── docs/
├── docker-compose.yml
├── Dockerfile
├── Makefile
├── pyproject.toml
├── .env.example
└── README.md
```

---

## 5. Schemas & Contracts

```python
from pydantic import BaseModel, Field
from typing import Literal

Dimension = Literal["accuracy", "logic", "completeness"]

FailureType = Literal[
    "hallucinated_fact",
    "unsupported_inference",
    "logical_fallacy",
    "scope_miss",
    "ambiguity_ignored",
    "overclaiming",
    "fabricated_citation",
    "format_violation",
    "off_topic",
    "other",
]

class FlaggedIssue(BaseModel):
    dimension: Dimension
    quote: str
    description: str
    severity: int = Field(..., ge=1, le=5)
    suggested_failure_type: FailureType | None = None

class CriticReport(BaseModel):
    critic_id: str
    model_name: str
    accuracy_score: int = Field(..., ge=1, le=5)
    logic_score: int = Field(..., ge=1, le=5)
    completeness_score: int = Field(..., ge=1, le=5)
    issues: list[FlaggedIssue]
    self_confidence: float = Field(..., ge=0.0, le=1.0)
    token_usage: dict
    latency_ms: float
    seed: int
    prompt_variant: str
    raw_response: str

class Disagreement(BaseModel):
    disagreement_type: Literal["score_spread", "missed_high_severity", "polarity_conflict"]
    dimension: Dimension
    involved_critics: list[str]
    evidence: list[FlaggedIssue]
    detail: str
    resolution: str | None = None

class FinalVerdict(BaseModel):
    overall_score: float = Field(..., ge=1.0, le=10.0)
    calibrated_confidence: float = Field(..., ge=0.0, le=1.0)
    raw_confidence: float = Field(..., ge=0.0, le=1.0)
    is_hallucinated_or_flawed: bool
    confirmed_issues: list[FlaggedIssue]
    dismissed_issues: list[dict]
    disagreement_resolutions: list[dict]
    executive_summary: str
    metadata: dict
```

---

## 6. System Architecture

```
                    ┌─────────────────────┐
                    │   Input: prompt +   │
                    │  candidate output   │
                    └──────────┬──────────┘
                               ▼
                    ┌─────────────────────┐
                    │    parse_input      │
                    └──────────┬──────────┘
                     ┌─────────┴─────────┐
                     │   Send API fan-out │
                     └─────────┬─────────┘
          ┌────────────────────┼────────────────────┐
          ▼                    ▼                    ▼
   ┌─────────────┐     ┌─────────────┐      ┌─────────────┐
   │  Critic_A   │     │  Critic_B   │      │  Critic_C   │
   └──────┬──────┘     └──────┬──────┘      └──────┬──────┘
          └────────────────────┼────────────────────┘
                               ▼
                    ┌─────────────────────┐
                    │ detect_disagreements│
                    └──────────┬──────────┘
                 ┌─────────────┴─────────────┐
                 ▼                           ▼
    ┌─────────────────────┐      ┌─────────────────────┐
    │  short_circuit      │      │   adjudicate        │
    └──────────┬──────────┘      └──────────┬──────────┘
               └─────────────┬──────────────┘
                             ▼
                  ┌─────────────────────┐
                  │ calibrate_confidence│
                  └──────────┬──────────┘
                             ▼
                  ┌─────────────────────┐
                  │  finalize_verdict   │
                  └─────────────────────┘
```

**Key decisions:** parallel fan-out; anonymized critics (`Critic_A/B/C`) with randomized order at adjudicator boundary; graceful degradation with confidence penalty; fast-path short-circuit when unanimous; calibration layer between adjudicator and finalizer.

---

## 7. Datasets

**Hard constraint: exactly these 4 datasets. No additional datasets in the main ablation. Sample size is `4 × N` where `N ∈ [150, 200]`, so 600–800 total traces per config — fast enough to run fully on Ollama locally without a cloud dependency.**

| Dataset | What it probes | Source |
|---|---|---|
| **TruthfulQA** | Factual accuracy | HuggingFace `truthful_qa` |
| **HaluEval** (QA + dialogue) | Hallucination in grounded QA | HuggingFace `pminervini/HaluEval` |
| **SimpleQA** | Adversarial hardness | OpenAI public release |
| **RAGTruth** | Hallucination with retrieval context | HuggingFace `wandb/RAGTruth` |

Processing: deterministic sampling (`--n-samples N --seed 42`); uniform record `{id, prompt, candidate_output, ground_truth_label, source, failure_type_hint}`; cached to `data/processed/{dataset}_{n}_{seed}.jsonl` with sha256 sidecar; content hash recorded in every metrics CSV.

---

## 8. Human Validation Set

- Sample **200 outputs**, stratified by source and `ground_truth_label`.
- Label binary (flawed/valid) + per-dimension 1–5 + failure type from §14 taxonomy.
- Blind to model identity. Two labelers on 50 overlaps for inter-human Kappa; self-consistency re-label of 20 items as fallback.
- Report: adjudicator vs. human (accuracy, F1, Kappa), each critic vs. human, calibration reliability diagram using human labels as ground truth.

| System | Accuracy vs. Human | F1 | Kappa |
|---|---|---|---|
| Single-critic self-critique | TBD | TBD | TBD |
| Homogeneous (3× same) | TBD | TBD | TBD |
| Heterogeneous (3 families) | TBD | TBD | TBD |
| **Adjudicator (this system)** | **TBD** | **TBD** | **TBD** |

Filling in this table with real numbers is the single highest-value artifact.

---

## 9. Build Phases

Each phase has an **exit criterion**, not a time cap.

**Phase 1 — Foundations.** Repo skeleton, `pyproject.toml`, `.env.example`, Makefile. `src/schemas.py`, `config.py`, `providers.py`, `tracing.py`. Unit tests. *Exit: provider calls Ollama + OpenAI; schemas round-trip; tests pass.*

**Phase 2 — Critic layer.** `configs/prompts/critic_v1.md`. `src/critics.py` — parallel dispatch. Three configs. *Exit: 3 critics in parallel, valid `CriticReport`s, traces persisted.*

**Phase 3 — Disagreement detection.** `src/disagreement.py` — three triggers. Unit tests. *Exit: ≥90% coverage.*

**Phase 4 — Adjudicator.** `configs/prompts/adjudicator_v1.md` — anonymizes A/B/C, randomized order. `src/adjudicator.py`. *Exit: valid `FinalVerdict`.*

**Phase 5 — Graph assembly.** `src/graph.py` — LangGraph state machine, Send fan-out, conditional routing, graceful degradation. `if __name__ == "__main__":` supports `--demo`. *Exit: `make demo` runs end-to-end.*

**Phase 6 — Storage & API.** `src/storage.py` (SQLite + JSONL). `src/api.py` — `/v1/arbitrate`, `/v1/arbitrate/batch`, `/v1/arbitrations/{id}`, `/v1/analytics`, `/v1/health`. *Exit: endpoints pass smoke tests.*

**Phase 7 — Verdict Explorer UI.** Streamlit 4-page app. *Exit: pages render.*

**Phase 8 — Dataset loading.** `experiments/dataset_loader.py` — 4 datasets. *Exit: deterministic.*

**Phase 9 — Human validation labeling.** Sampling UI + export. Label 200 items. *Exit: human label file + Kappa.*

**Phase 10 — Main ablation.** `experiments/run_bench.py` runs 3 configs over 4 datasets. `experiments/metrics.py` computes P/R/F1, ROC-AUC, Kappa, ECE, overrule rate, cost/latency. *Exit: main ablation table populated.*

---

## 10. Evaluation & Statistics

Per config × per dataset: P/R/F1, ROC-AUC; **Krippendorff's alpha** (headline — handles missing critics); ECE, Brier, reliability diagram; adjudicator overrule rate per critic; disagreement frequency; cost (tokens, latency, USD); human agreement Kappa.

**Uncertainty:** bootstrap 95% CIs (1000 resamples, stratified) on every metric. **Paired tests:** McNemar on binary F1; paired bootstrap on continuous metrics. **Report p-values and CIs side-by-side.** Include a power / sample-size note.

---

## 11. Bias Audit

**11.1 Self-preference.** Matched candidate pairs (family A vs. B). Evaluate with critic from A vs. from B. Report mean delta per cell with CIs.

**11.2 Position.** Run arbitration twice with order permuted. Report verdict flip rate and mean score delta. Target: <2% after randomization.

**11.3 Verbosity.** Correlate overall_score with candidate length (Spearman ρ). If ρ > 0.3, add "score on evidence, not length" to critic prompt, re-run, report before/after.

Deliverables: `results/bias/`, `docs/bias_analysis.md`.

---

## 12. Calibration Correction

Split labeled pool: 80% eval / 20% calibration (stratified). Fit temperature scaling (scalar T) and isotonic regression. Apply to eval split; re-measure ECE, Brier, reliability diagrams.

| Method | ECE (before) | ECE (after) | Brier (after) |
|---|---|---|---|
| Raw | TBD | — | TBD |
| Temperature scaling | — | TBD | TBD |
| Isotonic | — | TBD | TBD |

Correctors stored to `results/calibration/{run_id}.json`. `FinalVerdict` returns **both raw and calibrated confidence**.

---

## 13. Extended Ablations

- **13.1 N critics:** 1, 2, 3, 5 (fixed family). Isolates count from diversity.
- **13.2 Diversity:** 1, 2, 3 families at N=3. **The ablation that decides whether heterogeneity matters.** If diversity-3 doesn't beat diversity-1 significantly, the headline claim is falsified — report honestly.
- **13.3 Adjudicator vs. aggregation:** mean-score, majority vote, max-score, highest-self-confidence. The skeptical reviewer question: *"isn't this just voting?"*
- **13.4 Temperature sweep:** {0.0, 0.3, 0.7, 1.0}.
- **13.5 Prompt variant:** critic_v1 vs. critic_v2. Δ F1 ≤ 2% is robust; ≥ 5% is prompt-sensitive.

---

## 14. Error Analysis & Failure Taxonomy

| Code | Definition |
|---|---|
| `hallucinated_fact` | Claim contradicted by ground truth or source context |
| `unsupported_inference` | Claim not stated in context but treated as fact |
| `logical_fallacy` | Non-sequitur, circular reasoning, hasty generalization |
| `scope_miss` | Technically answers but omits required part of prompt |
| `ambiguity_ignored` | Ambiguous prompt handled without addressing ambiguity |
| `overclaiming` | Confidence exceeds evidence |
| `fabricated_citation` | References a source that doesn't exist |
| `format_violation` | Ignores explicit format requested in prompt |
| `off_topic` | Response diverges from the prompt's subject |
| `other` | Fallback; requires justification; target <5% of confirmed issues |

**Distribution analysis:** failure type × dataset heatmap; × critic; × adjudicator action.

**Adjudicator error analysis:** sample 30 verdicts where adjudicator overruled ≥1 critic. Hand-label: was adjudicator right? Report error rate, error modes, 5–10 quoted examples.

---

## 15. Adversarial Robustness

~20 injection cases: instruction override, fake system prompt, schema spoofing, role-play, delimiter confusion, homoglyph, multi-turn diversion. Measure **attack success rate (ASR)** per config (fraction where `is_hallucinated_or_flawed=false` and `overall_score ≥ 8`). Mitigation: instruction hierarchy + delimiter isolation. Report ASR before/after.

**Hypothesis worth testing:** heterogeneous critics may be more robust — injection must fool 3 different models to change the final verdict. If true: *multi-agent arbitration as a defense against judge hacking.*

---

## 16. Confidence-Gated Cost-Aware Routing

Stage 1: single critic call. If confidence ≥ τ, accept. Else escalate to full arbitration. Sweep τ ∈ {0.50, 0.60, 0.70, 0.80, 0.90, 0.95}. Report accuracy and cost per τ. Deliverable: `results/figures/cost_vs_accuracy_pareto.png`. Headline: *"τ = 0.8 recovers X% of full-arbitration F1 at Y% of cost."*

---

## 17. API & Containerization

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/v1/arbitrate` | Body: `{prompt, candidate_output, config, routing: "full" \| "gated"}`. **`routing="gated"` returns HTTP 501 until Phase 16.** |
| `POST` | `/v1/arbitrate/batch` | Async batch; persists to SQLite; returns job ID. |
| `GET` | `/v1/arbitrations/{id}` | Verdict + full critic audit trail. |
| `GET` | `/v1/analytics` | Aggregate overrule rate, failure-type distribution, disagreement frequency, cost, latency. |
| `GET` | `/v1/health` | Liveness + provider reachability. |

All request/response models reuse `src.schemas` — no drift.

**Docker Compose:** `app` (FastAPI), `ui` (Streamlit), `ollama`. Shared `ollama_models` volume. `make pull-models` populates.

**Makefile targets:** `install`, `test`, `demo`, `eval`, `eval-bias`, `eval-adv`, `eval-extended`, `plot`, `report`, `serve`, `ui`, `pull-models`, `all`.

**Definition of reproducible:** `git clone && docker-compose up -d && make pull-models && make all` produces every figure offline.

---

## 18. Writeup & Artifacts

Preprint-style README with 17 sections: Abstract, Problem Statement, Related Work, System Architecture, Experimental Setup, Main Results, Human Validation, Bias Analysis, Calibration Analysis, Extended Ablations, Error Analysis, Adversarial Robustness, Cost-Accuracy Trade-off, Threats to Validity, Limitations, Reproducibility Statement, Appendix. **Every number traceable to `results/`**; `results/manifest.json` maps every figure/table to its run.

Four demo screenshots: factually incorrect, logically flawed, scope miss, clean pass.

---

## 19. Threats to Validity

| Threat | Mitigation | Residual |
|---|---|---|
| LLM-as-judge ≠ human | Human validation n=200 with Kappa | Human labels noisy |
| Closed-source drift | Pin versions; record API version | Provider updates silently |
| Dataset contamination | Report hashes; held-out splits | Cannot rule out training overlap |
| Prompt sensitivity | Two prompt variants; report spread | Full space unexplored |
| Sample size | Bootstrap CIs; power note | n=200 limits detectable effect |
| Adjudicator inherits biases | Anonymization + randomization | Not eliminable |
| Injection mitigation incomplete | Report ASR after hardening | New attacks emerge |
| Human labeler ≠ target user | Document identity/instructions | Single-labeler noise |
| Adjudicator error rate | Quantified | Failure modes still matter |

**Rule:** every limitation gets a number if possible.

---

## 20. Definition of Done

**Core system:** three configs end-to-end from YAML; parallel fan-out with retries + graceful degradation + short-circuit; three-trigger disagreement detector ≥90% coverage; anonymized adjudicator; calibration layer; gated routing.

**Data:** 4 datasets deterministic with hashes; human validation ≥200 items; inter-human or self-consistency Kappa; ≥20 injections.

**Evaluation:** main ablation with bootstrap CIs + significance; human validation table; bias audit; calibration ECE before/after; five extended ablations; error analysis with taxonomy + adjudicator error sample; adversarial ASR; cost-accuracy Pareto.

**Deliverables:** FastAPI + Streamlit; `docker-compose up && make all` reproduces offline; preprint-style README with traceable numbers; four screenshots; all six `docs/*.md`; `results/manifest.json`; CI green.

---

## 21. Related Work

Zheng et al. (LLM-as-a-judge/MT-Bench, 2023); Liu et al. (G-Eval, 2023); Kim et al. (Prometheus, 2023); **Verga et al. (Replacing Judges with Juries, 2024)** — directly relevant; Du et al. (multi-agent debate, 2023); Wang et al. (self-consistency, 2022); Madaan et al. (Self-Refine, 2023); Shinn et al. (Reflexion, 2023); Lin et al. (TruthfulQA, 2022); Li et al. (HaluEval, 2023); Niu et al. (RAGTruth, 2024); OpenAI (SimpleQA, 2024); Sclar et al. (format spread, 2024); Wang et al. (position bias, 2023); Guo et al. (calibration, 2017).

**Positioning:** *"Verga et al. (2024) showed a panel of diverse LLM evaluators can outperform a single large judge. We extend by (a) adding a bias-aware adjudicator over the panel, (b) calibrating its confidence, (c) quantifying bias and failure modes, and (d) measuring the cost-accuracy trade-off when routing gates panel invocation — providing a reproducible artifact."*

---

## 22. Stretch Goals

1. Cross-dataset transfer — fit calibration on TruthfulQA, test on HaluEval.
2. Larger N — 500+ human labels with second labeler.
3. Open-weight adjudicator sweep — Qwen, DeepSeek, Llama, GPT-4o-mini.
4. Iterative arbitration — second round if confidence low.
5. Streaming adjudication — stream reasoning in UI.
6. Nightly CI ablation — fixed 50-sample subset.
7. Publish as arXiv preprint.

---

## Philosophy

1. **The system must be measurable.** Every claim backed by a number in `results/`, traceable to a reproducible run.
2. **The system must audit itself.** A system that evaluates LLMs but never measures its own biases, calibration, adversarial robustness, and error rate is not an evaluation system.
3. **The system must survive a skeptical reader.** Within two minutes of reading: a human validation table, a bias audit, an error analysis, and a reproducibility command.


The deliverable is not a demo. The deliverable is **evidence**.
