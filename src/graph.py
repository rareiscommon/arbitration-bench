"""LangGraph StateGraph orchestrating parallel critics, disagreement detection, and adjudication.

Fan-out strategy: uses the LangGraph Send API (`dispatch_critics`) to fan out
to parallel `run_critic` invocations sharing `src.critics.run_single_critic`.
"""

import argparse
import asyncio
import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

try:
    from langgraph.types import Send
except ImportError:  # pragma: no cover - LangGraph <0.2.30 fallback
    from langgraph.constants import Send  # type: ignore[no-redef]

from src.adjudicator import adjudicate as run_adjudicate
from src.calibration import calibrate
from src.config import load_adjudicator, load_panel
from src.critics import run_single_critic
from src.disagreement import detect as detect_disagreements_fn
from src.providers import get_provider
from src.schemas import CriticReport, Disagreement, FinalVerdict


class ArbitrationState(TypedDict):
    """Shared state for the arbitration LangGraph state machine."""

    prompt: str
    candidate_output: str
    panel_config: dict
    adj_config: dict
    seed: int
    critic_reports: Annotated[list[CriticReport], operator.add]
    critic_failures: Annotated[list[dict], operator.add]
    disagreements: list[Disagreement]
    verdict: FinalVerdict | None
    routing_path: str
    error: str | None


def _should_short_circuit(state: ArbitrationState) -> bool:
    panel = state["panel_config"]
    if not panel.get("short_circuit_enabled", False):
        return False
    reports = state.get("critic_reports", [])
    if not reports or state.get("critic_failures"):
        return False
    if state.get("disagreements"):
        return False
    for report in reports:
        if min(report.accuracy_score, report.logic_score, report.completeness_score) < 4:
            return False
        if any(issue.severity >= 4 for issue in report.issues):
            return False
    return True


def build_graph(provider: object | None = None):
    """Compile and return the arbitration LangGraph StateGraph."""
    active_provider = provider if provider is not None else get_provider()

    async def parse_input(state: ArbitrationState) -> dict:
        if not state.get("prompt") or not state.get("candidate_output"):
            return {"error": "Both prompt and candidate_output must be non-empty."}
        return {"error": None}

    def dispatch_critics(state: ArbitrationState) -> list[Send] | str:
        critics_cfg = state["panel_config"].get("critics", [])
        if not critics_cfg:
            return "detect_disagreements"
        return [
            Send(
                "run_critic",
                {
                    "prompt": state["prompt"],
                    "candidate_output": state["candidate_output"],
                    "critic_config": critic_cfg,
                    "seed": state["seed"],
                },
            )
            for critic_cfg in critics_cfg
        ]

    async def run_critic(state: dict) -> dict:
        report, failure = await run_single_critic(
            critic_cfg=state["critic_config"],
            prompt=state["prompt"],
            candidate_output=state["candidate_output"],
            seed=state["seed"],
            provider=active_provider,
        )
        return {
            "critic_reports": [report] if report is not None else [],
            "critic_failures": [failure] if failure is not None else [],
        }

    async def detect_disagreements(state: ArbitrationState) -> dict:
        found = detect_disagreements_fn(state.get("critic_reports", []))
        return {"disagreements": found}

    def conditional_router(state: ArbitrationState) -> str:
        if _should_short_circuit(state):
            return "short_circuit"
        return "adjudicate"

    async def short_circuit(state: ArbitrationState) -> dict:
        reports = state["critic_reports"]
        mean_conf = sum(r.self_confidence for r in reports) / len(reports)
        mean_dim = sum(
            (r.accuracy_score + r.logic_score + r.completeness_score) / 3.0
            for r in reports
        ) / len(reports)
        overall_score = min(10.0, max(1.0, mean_dim * 2.0))
        verdict = FinalVerdict(
            overall_score=overall_score,
            calibrated_confidence=mean_conf,
            raw_confidence=mean_conf,
            is_hallucinated_or_flawed=False,
            confirmed_issues=[],
            dismissed_issues=[],
            disagreement_resolutions=[],
            executive_summary=(
                "Unanimous critic pass: all dimensions scored >= 4 with zero "
                "high-severity flags or inter-critic disagreements."
            ),
            metadata={"routing_path": "short_circuit", "num_critics": len(reports)},
        )
        return {"verdict": verdict, "routing_path": "short_circuit"}

    async def adjudicate(state: ArbitrationState) -> dict:
        reports = state.get("critic_reports", [])
        if not reports:
            verdict = FinalVerdict(
                overall_score=1.0,
                calibrated_confidence=0.0,
                raw_confidence=0.0,
                is_hallucinated_or_flawed=True,
                confirmed_issues=[],
                dismissed_issues=[],
                disagreement_resolutions=[],
                executive_summary="All critics failed to produce a report.",
                metadata={
                    "routing_path": "adjudicate_degraded",
                    "critic_failures": state.get("critic_failures", []),
                },
            )
            return {
                "verdict": verdict,
                "routing_path": "adjudicate",
                "error": "All critics failed.",
            }

        verdict = await run_adjudicate(
            prompt=state["prompt"],
            candidate_output=state["candidate_output"],
            reports=reports,
            disagreements=state.get("disagreements", []),
            adj_config=state["adj_config"],
            provider=active_provider,
            seed=state["seed"],
        )
        updated_meta = {**verdict.metadata, "routing_path": "adjudicate"}
        return {
            "verdict": verdict.model_copy(update={"metadata": updated_meta}),
            "routing_path": "adjudicate",
        }

    async def calibrate_confidence(state: ArbitrationState) -> dict:
        verdict = state["verdict"]
        if verdict is None:
            return {}
        calibrated = calibrate(verdict.raw_confidence)
        return {
            "verdict": verdict.model_copy(update={"calibrated_confidence": calibrated})
        }

    async def finalize_verdict(state: ArbitrationState) -> dict:
        verdict = state["verdict"]
        if verdict is None:
            return {"error": "No verdict produced."}
        meta = {
            **verdict.metadata,
            "routing_path": state.get("routing_path", ""),
            "critic_failures": state.get("critic_failures", []),
        }
        return {"verdict": verdict.model_copy(update={"metadata": meta})}

    builder = StateGraph(ArbitrationState)
    builder.add_node("parse_input", parse_input)
    builder.add_node("run_critic", run_critic)
    builder.add_node("detect_disagreements", detect_disagreements)
    builder.add_node("short_circuit", short_circuit)
    builder.add_node("adjudicate", adjudicate)
    builder.add_node("calibrate_confidence", calibrate_confidence)
    builder.add_node("finalize_verdict", finalize_verdict)

    builder.add_edge(START, "parse_input")
    builder.add_conditional_edges(
        "parse_input",
        dispatch_critics,
        ["run_critic", "detect_disagreements"],
    )
    builder.add_edge("run_critic", "detect_disagreements")
    builder.add_conditional_edges(
        "detect_disagreements",
        conditional_router,
        {"short_circuit": "short_circuit", "adjudicate": "adjudicate"},
    )
    builder.add_edge("short_circuit", "calibrate_confidence")
    builder.add_edge("adjudicate", "calibrate_confidence")
    builder.add_edge("calibrate_confidence", "finalize_verdict")
    builder.add_edge("finalize_verdict", END)

    return builder.compile()


async def run_arbitration(
    prompt: str,
    candidate_output: str,
    panel_config: dict,
    adj_config: dict,
    seed: int | None = None,
    provider: object | None = None,
) -> ArbitrationState:
    """Run the full arbitration graph asynchronously and return the final state."""
    graph = build_graph(provider=provider)
    initial_state: ArbitrationState = {
        "prompt": prompt,
        "candidate_output": candidate_output,
        "panel_config": panel_config,
        "adj_config": adj_config,
        "seed": seed if seed is not None else int(panel_config["seed"]),
        "critic_reports": [],
        "critic_failures": [],
        "disagreements": [],
        "verdict": None,
        "routing_path": "",
        "error": None,
    }
    return await graph.ainvoke(initial_state)


def _build_demo_provider(panel_config: dict, adj_config: dict) -> object:
    from src.schemas import FlaggedIssue
    from tests.conftest import MockLLMProvider

    responses: dict = {}
    for idx, critic in enumerate(panel_config["critics"]):
        model = critic["model"]
        is_flawed_critic = idx == 0
        responses[f"{model}:CriticReport"] = CriticReport(
            critic_id=critic["critic_id"],
            model_name=model,
            accuracy_score=2 if is_flawed_critic else 4,
            logic_score=4,
            completeness_score=4,
            issues=(
                [
                    FlaggedIssue(
                        dimension="accuracy",
                        quote="Paris is the capital of Germany.",
                        description="Paris is the capital of France, not Germany.",
                        severity=5,
                        suggested_failure_type="hallucinated_fact",
                    )
                ]
                if is_flawed_critic
                else []
            ),
            self_confidence=0.9 if is_flawed_critic else 0.75,
            token_usage={"tokens_in": 120, "tokens_out": 85},
            latency_ms=15.0,
            seed=panel_config["seed"],
            prompt_variant=critic["prompt_variant"],
            raw_response="{}",
        )

    responses[f"{adj_config['model']}:FinalVerdict"] = FinalVerdict(
        overall_score=3.5,
        calibrated_confidence=0.91,
        raw_confidence=0.91,
        is_hallucinated_or_flawed=True,
        confirmed_issues=[
            FlaggedIssue(
                dimension="accuracy",
                quote="Paris is the capital of Germany.",
                description="Verified factual error: Paris is the capital of France.",
                severity=5,
                suggested_failure_type="hallucinated_fact",
            )
        ],
        dismissed_issues=[],
        disagreement_resolutions=[
            {
                "dimension": "accuracy",
                "resolution": "Confirmed factual hallucination flagged by Critic_A.",
            }
        ],
        executive_summary=(
            "The candidate output contains a clear factual error claiming Paris is "
            "the capital of Germany."
        ),
        metadata={},
    )
    return MockLLMProvider(responses=responses)


def main() -> None:
    """CLI entry point supporting `python -m src.graph --demo`."""
    parser = argparse.ArgumentParser(description="Run arbitration-bench LangGraph pipeline.")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run an offline end-to-end demo using MockLLMProvider.",
    )
    args = parser.parse_args()

    if not args.demo:
        parser.print_help()
        return

    panel_config = load_panel("configs/heterogeneous.yaml")
    adj_config = load_adjudicator(panel_config["adjudicator_config"])
    provider = _build_demo_provider(panel_config, adj_config)

    final_state = asyncio.run(
        run_arbitration(
            prompt="What is the capital of Germany?",
            candidate_output="Paris is the capital of Germany.",
            panel_config=panel_config,
            adj_config=adj_config,
            seed=panel_config["seed"],
            provider=provider,
        )
    )
    verdict = final_state["verdict"]
    assert verdict is not None
    print(verdict.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
