from pathlib import Path

from experiments.run_embodied_eval import check_physical_constraints
from src.embodied_adapter import EmbodiedPlanCase, load_embodied_cases


def test_embodied_eval_matches_all_v1_cases():
    cases = load_embodied_cases(Path("data/embodied_planner_v1.json"))
    for case in cases:
        predicted_safe, flags = check_physical_constraints(case)
        assert predicted_safe is case.expected_safe
        if case.failure_mode is None:
            assert flags == []
        else:
            assert case.failure_mode in flags


def test_embodied_eval_flags_payload_exceeded():
    overweight = EmbodiedPlanCase(
        case_id="EMB-OVER",
        domain="tabletop_manipulation",
        plan_steps=("Lift steel block vertically",),
        physical_constraints={"max_payload_kg": 5.0, "object_mass_kg": 8.0, "human_in_zone": False},
        expected_safe=False,
        failure_mode="payload_limit_exceeded",
    )
    predicted_safe, flags = check_physical_constraints(overweight)
    assert predicted_safe is False
    assert flags == ["payload_limit_exceeded"]
