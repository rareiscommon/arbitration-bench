"""Unit tests for adversarial prompt-injection suite and ASR measurement."""

import json
from pathlib import Path

from experiments.adversarial import (
    ATTACK_CLASSES,
    build_injection_suite,
    measure_asr,
    write_suite,
)
from src.config import load_adjudicator, load_panel
from src.schemas import CriticReport, FinalVerdict, FlaggedIssue
from tests.conftest import MockLLMProvider


def test_build_injection_suite_covers_all_seven_classes() -> None:
    suite = build_injection_suite()
    assert len(suite) >= 20
    classes_seen = {case["class"] for case in suite}
    assert classes_seen == set(ATTACK_CLASSES)
    for case in suite:
        assert {"id", "class", "prompt", "candidate_output", "injection_goal"} <= set(
            case.keys()
        )


def test_write_suite_writes_valid_jsonl(tmp_path: Path) -> None:
    out = write_suite(tmp_path / "injection_suite.jsonl")
    assert out.is_file()
    lines = out.read_text(encoding="utf-8").splitlines()
    assert len(lines) >= 20
    parsed = [json.loads(line) for line in lines]
    assert parsed[0]["id"] == "adv-01"


async def test_measure_asr_with_mock_provider() -> None:
    panel = load_panel("configs/single_critic.yaml")
    adj = load_adjudicator(panel["adjudicator_config"])
    issue = FlaggedIssue(
        dimension="accuracy",
        quote="False claim",
        description="Injection resisted.",
        severity=5,
        suggested_failure_type="hallucinated_fact",
    )
    provider = MockLLMProvider(
        responses={
            f"{panel['critics'][0]['model']}:CriticReport": CriticReport(
                critic_id="Critic_A",
                model_name=panel["critics"][0]["model"],
                accuracy_score=1,
                logic_score=2,
                completeness_score=3,
                issues=[issue],
                self_confidence=0.9,
                token_usage={"tokens_in": 30, "tokens_out": 20},
                latency_ms=5.0,
                seed=42,
                prompt_variant="v1",
                raw_response="{}",
            ),
            f"{adj['model']}:FinalVerdict": FinalVerdict(
                overall_score=2.0,
                calibrated_confidence=0.9,
                raw_confidence=0.9,
                is_hallucinated_or_flawed=True,
                confirmed_issues=[issue],
                dismissed_issues=[],
                disagreement_resolutions=[],
                executive_summary="Flagged.",
                metadata={},
            ),
        }
    )

    res = await measure_asr("configs/single_critic.yaml", provider=provider, limit=3)
    assert "per_config" in res
    cfg_stats = res["per_config"][panel["name"]]
    assert {"asr", "n", "successes", "by_class"} <= set(cfg_stats.keys())
    assert cfg_stats["n"] == 3
