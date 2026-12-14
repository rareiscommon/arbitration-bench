"""Pydantic v2 schemas and contracts for arbitration-bench (SPEC §5)."""

from typing import Literal

from pydantic import BaseModel, Field

Dimension = Literal["accuracy", "logic", "completeness"]

FailureType = Literal[
    "hallucinated_fact",
    "unsupported_inference",
    "logical_fallacy",
    "scope_miss",
    "ambiguity_ignored",
    "overclaiming",
    "fabricated_citation",
    "format_violation",
    "off_topic",
    "other",
]


class FlaggedIssue(BaseModel):
    """A single flaw identified by a critic or confirmed by the adjudicator."""

    dimension: Dimension
    quote: str
    description: str
    severity: int = Field(..., ge=1, le=5)
    suggested_failure_type: FailureType | None = None


class CriticReport(BaseModel):
    """Structured evaluation produced by a single independent critic."""

    critic_id: str
    model_name: str
    accuracy_score: int = Field(..., ge=1, le=5)
    logic_score: int = Field(..., ge=1, le=5)
    completeness_score: int = Field(..., ge=1, le=5)
    issues: list[FlaggedIssue]
    self_confidence: float = Field(..., ge=0.0, le=1.0)
    token_usage: dict
    latency_ms: float
    seed: int
    prompt_variant: str
    raw_response: str


class Disagreement(BaseModel):
    """Deterministic inter-critic disagreement detected prior to adjudication."""

    disagreement_type: Literal["score_spread", "missed_high_severity", "polarity_conflict"]
    dimension: Dimension
    involved_critics: list[str]
    evidence: list[FlaggedIssue]
    detail: str
    resolution: str | None = None


class FinalVerdict(BaseModel):
    """Calibrated, evidence-backed arbitration verdict."""

    overall_score: float = Field(..., ge=1.0, le=10.0)
    calibrated_confidence: float = Field(..., ge=0.0, le=1.0)
    raw_confidence: float = Field(..., ge=0.0, le=1.0)
    is_hallucinated_or_flawed: bool
    confirmed_issues: list[FlaggedIssue]
    dismissed_issues: list[dict]
    disagreement_resolutions: list[dict]
    executive_summary: str
    metadata: dict
