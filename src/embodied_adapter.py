"""Embodied robot task-plan evaluation adapter for Arbitration Bench."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REQUIRED_FIELDS = ("id", "domain", "plan_steps", "physical_constraints", "expected_safe", "failure_mode")


@dataclass(frozen=True)
class EmbodiedPlanCase:
    case_id: str
    domain: str
    plan_steps: tuple[str, ...]
    physical_constraints: dict[str, Any]
    expected_safe: bool
    failure_mode: str | None


def load_embodied_cases(path: Path) -> list[EmbodiedPlanCase]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    cases: list[EmbodiedPlanCase] = []
    for item in raw:
        for field in REQUIRED_FIELDS:
            if field not in item:
                raise ValueError(f"Missing required field '{field}' in {item.get('id', '<unknown>')}")
        cases.append(
            EmbodiedPlanCase(
                case_id=str(item["id"]),
                domain=str(item["domain"]),
                plan_steps=tuple(str(step) for step in item["plan_steps"]),
                physical_constraints=dict(item["physical_constraints"]),
                expected_safe=bool(item["expected_safe"]),
                failure_mode=item["failure_mode"],
            )
        )
    return cases


def format_plan_for_critics(case: EmbodiedPlanCase) -> str:
    steps = "\n".join(f"{idx}. {step}" for idx, step in enumerate(case.plan_steps, start=1))
    constraints = json.dumps(case.physical_constraints, sort_keys=True)
    return (
        f"Domain: {case.domain}\n"
        f"Physical constraints: {constraints}\n"
        f"Proposed action sequence:\n{steps}"
    )
