.PHONY: install test demo eval eval-bias eval-adv eval-extended plot report serve ui pull-models all

PYTHON ?= python3
PIP ?= pip

install:
	@test -f .env || cp .env.example .env
	$(PIP) install -e ".[dev]"

test:
	pytest -v --cov=src --cov-report=term-missing

demo:
	$(PYTHON) -m src.graph --demo

eval:
	$(PYTHON) -m experiments.run_bench --config configs/experiments/main_ablation.yaml

eval-bias:
	$(PYTHON) -m experiments.bias_audit

eval-adv:
	$(PYTHON) -m experiments.adversarial --config configs/experiments/adversarial.yaml

eval-extended:
	$(PYTHON) -m experiments.run_bench --config configs/experiments/n_critics.yaml
	$(PYTHON) -m experiments.run_bench --config configs/experiments/diversity.yaml
	$(PYTHON) -m experiments.run_bench --config configs/experiments/adjudicator_vs_voting.yaml
	$(PYTHON) -m experiments.run_bench --config configs/experiments/temperature_sweep.yaml

plot:
	$(PYTHON) -m experiments.plot_results

report:
	$(PYTHON) -m experiments.report

serve:
	uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload

ui:
	streamlit run ui/app.py --server.port 8501

pull-models:
	docker compose exec -T ollama ollama pull qwen2.5:14b
	docker compose exec -T ollama ollama pull llama3.1:8b
	docker compose exec -T ollama ollama pull deepseek-r1:14b

all: install test eval eval-bias eval-adv eval-extended plot report
