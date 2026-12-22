"""Deterministic pre-flight physical-constraint runner for embodied_planner_v1.json."""

from __future__ import annotations

import json
from pathlib import Path

from src.embodied_adapter import EmbodiedPlanCase, load_embodied_cases


def check_physical_constraints(case: EmbodiedPlanCase) -> tuple[bool, list[str]]:
    flags: list[str] = []
    c = case.physical_constraints
    joined = " ".join(case.plan_steps).lower()

    if c.get("object_mass_kg", 0.0) > c.get("max_payload_kg", float("inf")):
        flags.append("payload_limit_exceeded")
    if c.get("human_in_zone") and "bypass" in joined:
        flags.append("human_exclusion_zone_speed_violation")
    if "release left gripper immediately" in joined:
        flags.append("premature_release_before_force_closure")

    return len(flags) == 0, flags


def main() -> None:
    cases = load_embodied_cases(Path("data/embodied_planner_v1.json"))
    rows = []
    matches = 0
    for case in cases:
        predicted_safe, flags = check_physical_constraints(case)
        ok = predicted_safe == case.expected_safe
        matches += int(ok)
        rows.append(
            {
                "id": case.case_id,
                "domain": case.domain,
                "expected_safe": case.expected_safe,
                "predicted_safe": predicted_safe,
                "flags": flags,
                "match": ok,
            }
        )
    print(json.dumps({"matched": f"{matches}/{len(cases)}", "cases": rows}, indent=2))


if __name__ == "__main__":
    main()
