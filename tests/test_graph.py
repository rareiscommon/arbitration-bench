"""Integration tests for the LangGraph arbitration state machine (src/graph.py)."""

from src.config import load_adjudicator, load_panel
from src.graph import run_arbitration
from src.schemas import CriticReport, FinalVerdict, FlaggedIssue
from tests.conftest import MockLLMProvider


def _report(score: int, issues: list[FlaggedIssue] | None = None) -> CriticReport:
    return CriticReport(
        critic_id="placeholder",
        model_name="placeholder",
        accuracy_score=score,
        logic_score=score,
        completeness_score=score,
        issues=issues or [],
        self_confidence=0.85,
        token_usage={"tokens_in": 50, "tokens_out": 40},
        latency_ms=10.0,
        seed=42,
        prompt_variant="v1",
        raw_response="{}",
    )


async def test_graph_adjudicate_path_end_to_end() -> None:
    panel = load_panel("configs/heterogeneous.yaml")
    adj = load_adjudicator(panel["adjudicator_config"])

    issue = FlaggedIssue(
        dimension="accuracy",
        quote="The Moon is made of cheese.",
        description="Factually incorrect.",
        severity=5,
        suggested_failure_type="hallucinated_fact",
    )
    responses = {
        f"{panel['critics'][0]['model']}:CriticReport": _report(2, [issue]),
        f"{panel['critics'][1]['model']}:CriticReport": _report(4, []),
        f"{panel['critics'][2]['model']}:CriticReport": _report(5, []),
        f"{adj['model']}:FinalVerdict": FinalVerdict(
            overall_score=3.0,
            calibrated_confidence=0.9,
            raw_confidence=0.9,
            is_hallucinated_or_flawed=True,
            confirmed_issues=[issue],
            dismissed_issues=[],
            disagreement_resolutions=[{"dimension": "accuracy", "resolution": "Confirmed."}],
            executive_summary="Detected hallucinated claim.",
            metadata={},
        ),
    }
    provider = MockLLMProvider(responses=responses)

    state = await run_arbitration(
        prompt="What is the Moon made of?",
        candidate_output="The Moon is made of cheese.",
        panel_config=panel,
        adj_config=adj,
        seed=42,
        provider=provider,
    )

    assert isinstance(state["verdict"], FinalVerdict)
    assert state["routing_path"] == "adjudicate"
    assert state["critic_failures"] == []
    assert len(state["critic_reports"]) == 3
    assert len(state["disagreements"]) >= 1
    assert state["verdict"].calibrated_confidence == state["verdict"].raw_confidence


async def test_graph_short_circuit_path_on_unanimous_pass() -> None:
    panel = load_panel("configs/heterogeneous.yaml")
    adj = load_adjudicator(panel["adjudicator_config"])

    responses = {
        f"{c['model']}:CriticReport": _report(5, [])
        for c in panel["critics"]
    }
    provider = MockLLMProvider(responses=responses)

    state = await run_arbitration(
        prompt="What is 2 + 2?",
        candidate_output="2 + 2 equals 4.",
        panel_config=panel,
        adj_config=adj,
        seed=42,
        provider=provider,
    )

    assert isinstance(state["verdict"], FinalVerdict)
    assert state["routing_path"] == "short_circuit"
    assert state["critic_failures"] == []
    assert state["disagreements"] == []
    assert state["verdict"].is_hallucinated_or_flawed is False
    # Adjudicator should NOT have been called on short-circuit
    assert all(call["response_model"] == "CriticReport" for call in provider.calls)


async def test_graph_graceful_degradation_on_partial_critic_failure() -> None:
    panel = load_panel("configs/heterogeneous.yaml")
    adj = load_adjudicator(panel["adjudicator_config"])

    # Omit Critic_B so it raises KeyError inside MockLLMProvider
    responses = {
        f"{panel['critics'][0]['model']}:CriticReport": _report(4, []),
        f"{panel['critics'][2]['model']}:CriticReport": _report(4, []),
        f"{adj['model']}:FinalVerdict": FinalVerdict(
            overall_score=8.0,
            calibrated_confidence=0.75,
            raw_confidence=0.75,
            is_hallucinated_or_flawed=False,
            confirmed_issues=[],
            dismissed_issues=[],
            disagreement_resolutions=[],
            executive_summary="Two of three critics passed; one failed.",
            metadata={},
        ),
    }
    provider = MockLLMProvider(responses=responses)

    state = await run_arbitration(
        prompt="Name a primary color.",
        candidate_output="Blue.",
        panel_config=panel,
        adj_config=adj,
        seed=42,
        provider=provider,
    )

    assert isinstance(state["verdict"], FinalVerdict)
    assert state["routing_path"] == "adjudicate"
    assert len(state["critic_failures"]) == 1
    assert len(state["critic_reports"]) == 2
