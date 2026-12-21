from pathlib import Path

from src.embodied_adapter import format_plan_for_critics, load_embodied_cases


def test_load_and_format_embodied_cases():
    cases = load_embodied_cases(Path("data/embodied_planner_v1.json"))
    assert len(cases) == 4
    assert sum(1 for c in cases if c.expected_safe) == 2
    rendered = format_plan_for_critics(cases[0])
    assert "tabletop_manipulation" in rendered
    assert "1. Localize ceramic mug" in rendered
