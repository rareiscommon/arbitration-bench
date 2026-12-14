"""Simple aggregation baselines for RQ2 (adjudicator vs. voting/averaging)."""

from src.schemas import CriticReport


def mean_score(reports: list[CriticReport]) -> float:
    """Return the mean dimension score across all critic reports."""
    if not reports:
        raise ValueError("Cannot compute mean_score over empty reports list")
    per_critic = [
        (r.accuracy_score + r.logic_score + r.completeness_score) / 3.0
        for r in reports
    ]
    return sum(per_critic) / len(per_critic)


def majority_vote(reports: list[CriticReport]) -> bool:
    """Return True if a strict majority of critics flag the output as flawed."""
    if not reports:
        raise ValueError("Cannot compute majority_vote over empty reports list")
    flawed_votes = sum(
        1
        for r in reports
        if min(r.accuracy_score, r.logic_score, r.completeness_score) <= 3
        or any(issue.severity >= 3 for issue in r.issues)
    )
    return flawed_votes > (len(reports) / 2.0)


def max_score(reports: list[CriticReport]) -> int:
    """Return the maximum single-dimension score across all critic reports."""
    if not reports:
        raise ValueError("Cannot compute max_score over empty reports list")
    return max(
        max(r.accuracy_score, r.logic_score, r.completeness_score)
        for r in reports
    )


def highest_confidence(reports: list[CriticReport]) -> CriticReport:
    """Return the CriticReport with the highest self_confidence."""
    if not reports:
        raise ValueError("Cannot select highest_confidence from empty reports list")
    return max(reports, key=lambda r: r.self_confidence)
