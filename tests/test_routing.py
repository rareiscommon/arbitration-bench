"""Unit and API integration tests for confidence-gated routing (src/routing.py)."""

from pathlib import Path

from fastapi.testclient import TestClient

import src.providers as providers_mod
from src.api import app
from src.config import load_adjudicator, load_panel
from src.routing import route_and_arbitrate, sweep_thresholds
from src.schemas import CriticReport, FinalVerdict
from src.storage import VerdictStore
from tests.conftest import MockLLMProvider


def _make_provider(stage1_conf: float) -> MockLLMProvider:
    panel = load_panel("configs/heterogeneous.yaml")
    adj = load_adjudicator(panel["adjudicator_config"])
    responses: dict = {
        f"{c['model']}:CriticReport": CriticReport(
            critic_id="placeholder",
            model_name="placeholder",
            accuracy_score=5,
            logic_score=5,
            completeness_score=5,
            issues=[],
            self_confidence=stage1_conf,
            token_usage={"tokens_in": 40, "tokens_out": 20, "cost_usd": 0.001},
            latency_ms=10.0,
            seed=42,
            prompt_variant="v1",
            raw_response="{}",
        )
        for c in panel["critics"]
    }
    responses[f"{adj['model']}:FinalVerdict"] = FinalVerdict(
        overall_score=9.0,
        calibrated_confidence=0.9,
        raw_confidence=0.9,
        is_hallucinated_or_flawed=False,
        confirmed_issues=[],
        dismissed_issues=[],
        disagreement_resolutions=[],
        executive_summary="Escalated clean pass.",
        metadata={},
    )
    return MockLLMProvider(responses=responses)


async def test_route_and_arbitrate_gated_fast(tmp_path: Path) -> None:
    store = VerdictStore(tmp_path / "v.db", tmp_path / "traces")
    provider = _make_provider(stage1_conf=0.92)

    res = await route_and_arbitrate(
        prompt="What is 2+2?",
        candidate_output="4",
        panel_config_path="configs/heterogeneous.yaml",
        adj_config_path="configs/adjudicator.yaml",
        provider=provider,
        store=store,
        seed=42,
        threshold=0.85,
    )
    assert res["routing_path"] == "gated_fast"
    assert len(provider.calls) == 1
    assert isinstance(res["verdict"], FinalVerdict)


async def test_route_and_arbitrate_gated_escalated(tmp_path: Path) -> None:
    store = VerdictStore(tmp_path / "v.db", tmp_path / "traces")
    provider = _make_provider(stage1_conf=0.60)

    res = await route_and_arbitrate(
        prompt="What is 2+2?",
        candidate_output="4",
        panel_config_path="configs/heterogeneous.yaml",
        adj_config_path="configs/adjudicator.yaml",
        provider=provider,
        store=store,
        seed=42,
        threshold=0.85,
    )
    assert res["routing_path"] == "gated_escalated"
    assert len(provider.calls) >= 4  # 1 stage1 + 3 panel critics


async def test_sweep_thresholds_returns_one_entry_per_threshold(tmp_path: Path) -> None:
    store = VerdictStore(tmp_path / "v.db", tmp_path / "traces")
    provider = _make_provider(stage1_conf=0.75)

    results = await sweep_thresholds(
        prompt="What is 2+2?",
        candidate_output="4",
        panel_config_path="configs/heterogeneous.yaml",
        adj_config_path="configs/adjudicator.yaml",
        provider=provider,
        store=store,
        thresholds=[0.50, 0.80, 0.95],
        seed=42,
    )
    assert len(results) == 3
    assert [r["routing_path"] for r in results] == [
        "gated_fast",
        "gated_escalated",
        "gated_escalated",
    ]


def test_api_gated_routing_returns_200(tmp_path: Path, monkeypatch) -> None:
    app.state.store = VerdictStore(tmp_path / "v.db", tmp_path / "traces")
    provider = _make_provider(stage1_conf=0.92)
    monkeypatch.setattr(providers_mod, "get_provider", lambda: provider)

    client = TestClient(app)
    resp = client.post(
        "/v1/arbitrate",
        json={
            "prompt": "What is 2+2?",
            "candidate_output": "4",
            "config": "configs/heterogeneous.yaml",
            "routing": "gated",
            "seed": 42,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "verdict_id" in body
    assert body["verdict"]["metadata"]["routing_path"] == "gated_fast"
