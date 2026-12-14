---
tags: [arbitration-bench, ai-research, masters-thesis]
created: 2026-12-11
project: arbitration-bench
---

# Arbitration Bench

> **Entry point for the arbitration-bench project.** Every file below is both executable (raw form) and Obsidian-readable (`.md` sibling with frontmatter).

## Research Documents

- [[SPEC]] — full research specification (22 sections, RQ1–RQ8)
- [[README]] — preprint-style summary (populated after `make report`)

## Foundation Files (Batch 2)

`pyproject.toml` · `Makefile` · `Dockerfile` · `docker-compose.yml` · `.env.example` · `.gitignore` · `.dockerignore`

## Configs (Batch 3)

Model panels: `heterogeneous.yaml` · `homogeneous.yaml` · `single_critic.yaml` · `adjudicator.yaml`

Experiments: `main_ablation.yaml` · `n_critics.yaml` · `diversity.yaml` · `adjudicator_vs_voting.yaml` · `temperature_sweep.yaml` · `adversarial.yaml`

## Prompts (Batch 4)

`critic_v1.md` · `critic_v2.md` · `adjudicator_v1.md` · `short_circuit.md`

## Schema & Tests (Batch 5)

`storage_schema.sql` · `tests/conftest.py`

## Documentation (Turn 4)

`docs/architecture.md` · `docs/experiments.md` · `docs/bias_analysis.md` · `docs/error_analysis.md` · `docs/adversarial.md` · `docs/threats_to_validity.md`
