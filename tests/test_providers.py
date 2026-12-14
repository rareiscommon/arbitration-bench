"""Async unit tests for provider contract, critics dispatch, and adjudicator."""

import json

from src.adjudicator import adjudicate
from src.config import load_adjudicator, load_panel
from src.critics import run_critics
from src.schemas import CriticReport, FinalVerdict, FlaggedIssue
from tests.conftest import MockLLMProvider


def _sample_report(critic_id: str = "Critic_A", model_name: str = "m") -> CriticReport:
    return CriticReport(
        critic_id=critic_id,
        model_name=model_name,
        accuracy_score=4,
        logic_score=4,
        completeness_score=4,
        issues=[],
        self_confidence=0.85,
        token_usage={"tokens_in": 10, "tokens_out": 10},
        latency_ms=5.0,
        seed=42,
        prompt_variant="v1",
        raw_response="{}",
    )


async def test_mock_provider_acomplete_structured_contract() -> None:
    expected = _sample_report()
    provider = MockLLMProvider(responses={"test-model:CriticReport": expected})

    result, meta = await provider.acomplete_structured(
        model="test-model",
        prompt="Evaluate this",
        response_model=CriticReport,
        temperature=0.2,
        max_tokens=512,
        seed=42,
    )

    assert isinstance(result, CriticReport)
    assert result == expected
    assert {"tokens_in", "tokens_out", "latency_ms", "cost_usd", "raw_response"}.issubset(
        meta.keys()
    )


async def test_run_critics_attaches_config_metadata_and_isolates_failures() -> None:
    panel = load_panel("configs/heterogeneous.yaml")
    # Seed only 2 of the 3 critic models so Critic_B raises KeyError and is isolated
    c0 = panel["critics"][0]["model"]
    c2 = panel["critics"][2]["model"]
    provider = MockLLMProvider(
        responses={
            f"{c0}:CriticReport": _sample_report("placeholder", "placeholder"),
            f"{c2}:CriticReport": _sample_report("placeholder", "placeholder"),
        }
    )

    reports, failures = await run_critics(
        panel=panel,
        prompt="What is 2+2?",
        candidate_output="4",
        seed=42,
        provider=provider,
    )

    assert len(reports) == 2
    assert {r.critic_id for r in reports} == {"Critic_A", "Critic_C"}
    assert len(failures) == 1
    assert failures[0]["critic_id"] == "Critic_B"


async def test_adjudicate_anonymizes_and_randomizes_order() -> None:
    adj_cfg = load_adjudicator("configs/adjudicator.yaml")
    verdict_stub = FinalVerdict(
        overall_score=8.0,
        calibrated_confidence=0.9,
        raw_confidence=0.9,
        is_hallucinated_or_flawed=False,
        confirmed_issues=[],
        dismissed_issues=[],
        disagreement_resolutions=[],
        executive_summary="Clean pass.",
        metadata={},
    )
    provider = MockLLMProvider(
        responses={f"{adj_cfg['model']}:FinalVerdict": verdict_stub}
    )

    reports = [
        _sample_report("RealCritic_One", "secret-model-1"),
        _sample_report("RealCritic_Two", "secret-model-2"),
        _sample_report("RealCritic_Three", "secret-model-3"),
    ]
    verdict = await adjudicate(
        prompt="Explain gravity.",
        candidate_output="Gravity attracts mass.",
        reports=reports,
        disagreements=[],
        adj_config=adj_cfg,
        provider=provider,
        seed=42,
    )

    assert isinstance(verdict, FinalVerdict)
    sent_prompt = provider.calls[0]["prompt"]
    assert "RealCritic_One" not in sent_prompt
    assert "secret-model-1" not in sent_prompt
    assert "Critic_A" in sent_prompt
    assert "Critic_B" in sent_prompt
    assert "Critic_C" in sent_prompt
    assert verdict.metadata["anonymized"] is True
    assert verdict.metadata["randomized"] is True
    assert len(verdict.metadata["critic_order"]) == 3
    # Verify JSON-formatted disagreements & reports were injected
    assert json.dumps([]) in sent_prompt
    # Keep FlaggedIssue import used
    assert FlaggedIssue.__name__ == "FlaggedIssue"
