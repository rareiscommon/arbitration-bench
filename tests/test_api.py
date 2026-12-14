"""Integration tests for FastAPI endpoints (src/api.py)."""

from pathlib import Path

from fastapi.testclient import TestClient

import src.providers as providers_mod
from src.api import app
from src.config import load_adjudicator, load_panel
from src.schemas import CriticReport, FinalVerdict, FlaggedIssue
from src.storage import VerdictStore
from tests.conftest import MockLLMProvider


def _seeded_provider() -> MockLLMProvider:
    panel = load_panel("configs/heterogeneous.yaml")
    adj = load_adjudicator(panel["adjudicator_config"])
    issue = FlaggedIssue(
        dimension="accuracy",
        quote="Berlin is in France.",
        description="Berlin is in Germany.",
        severity=5,
        suggested_failure_type="hallucinated_fact",
    )
    responses = {
        f"{panel['critics'][0]['model']}:CriticReport": CriticReport(
            critic_id="placeholder",
            model_name="placeholder",
            accuracy_score=2,
            logic_score=4,
            completeness_score=4,
            issues=[issue],
            self_confidence=0.9,
            token_usage={"tokens_in": 40, "tokens_out": 20},
            latency_ms=10.0,
            seed=42,
            prompt_variant="v1",
            raw_response="{}",
        ),
        f"{panel['critics'][1]['model']}:CriticReport": CriticReport(
            critic_id="placeholder",
            model_name="placeholder",
            accuracy_score=4,
            logic_score=4,
            completeness_score=4,
            issues=[],
            self_confidence=0.8,
            token_usage={"tokens_in": 40, "tokens_out": 20},
            latency_ms=10.0,
            seed=42,
            prompt_variant="v1",
            raw_response="{}",
        ),
        f"{panel['critics'][2]['model']}:CriticReport": CriticReport(
            critic_id="placeholder",
            model_name="placeholder",
            accuracy_score=5,
            logic_score=4,
            completeness_score=4,
            issues=[],
            self_confidence=0.8,
            token_usage={"tokens_in": 40, "tokens_out": 20},
            latency_ms=10.0,
            seed=42,
            prompt_variant="v1",
            raw_response="{}",
        ),
        f"{adj['model']}:FinalVerdict": FinalVerdict(
            overall_score=3.5,
            calibrated_confidence=0.9,
            raw_confidence=0.9,
            is_hallucinated_or_flawed=True,
            confirmed_issues=[issue],
            dismissed_issues=[],
            disagreement_resolutions=[],
            executive_summary="Detected factual error.",
            metadata={},
        ),
    }
    return MockLLMProvider(responses=responses)


def test_health_endpoint() -> None:
    client = TestClient(app)
    resp = client.get("/v1/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_arbitrate_and_get_arbitration_round_trip(
    tmp_path: Path, monkeypatch
) -> None:
    app.state.store = VerdictStore(tmp_path / "v.db", tmp_path / "traces")
    provider = _seeded_provider()
    monkeypatch.setattr(providers_mod, "get_provider", lambda: provider)

    client = TestClient(app)
    resp = client.post(
        "/v1/arbitrate",
        json={
            "prompt": "Where is Berlin?",
            "candidate_output": "Berlin is in France.",
            "config": "configs/heterogeneous.yaml",
            "routing": "full",
            "seed": 42,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "verdict_id" in body
    assert "trace_id" in body
    assert body["verdict"]["is_hallucinated_or_flawed"] is True

    get_resp = client.get(f"/v1/arbitrations/{body['verdict_id']}")
    assert get_resp.status_code == 200
    stored = get_resp.json()
    assert stored["verdict_id"] == body["verdict_id"]
    assert len(stored["critic_reports"]) == 3
