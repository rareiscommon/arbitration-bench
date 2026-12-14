"""Deterministic inter-critic disagreement detection (pure, no LLM calls)."""

from collections import defaultdict

from src.schemas import CriticReport, Dimension, Disagreement, FlaggedIssue

_DIMENSIONS: tuple[tuple[Dimension, str], ...] = (
    ("accuracy", "accuracy_score"),
    ("logic", "logic_score"),
    ("completeness", "completeness_score"),
)


def _normalize_quote(quote: str) -> str:
    return " ".join(quote.strip().lower().split())


def _detect_score_spread(reports: list[CriticReport]) -> list[Disagreement]:
    disagreements: list[Disagreement] = []
    for dim, attr in _DIMENSIONS:
        scores = [(r.critic_id, getattr(r, attr)) for r in reports]
        min_critic, min_score = min(scores, key=lambda item: item[1])
        max_critic, max_score = max(scores, key=lambda item: item[1])
        spread = max_score - min_score
        if spread >= 2:
            evidence = [
                issue
                for r in reports
                for issue in r.issues
                if issue.dimension == dim
            ]
            involved = sorted({min_critic, max_critic} | {r.critic_id for r in reports})
            disagreements.append(
                Disagreement(
                    disagreement_type="score_spread",
                    dimension=dim,
                    involved_critics=involved,
                    evidence=evidence,
                    detail=(
                        f"Score spread of {spread} on {dim}: "
                        f"{min_critic}={min_score} vs {max_critic}={max_score}."
                    ),
                )
            )
    return disagreements


def _detect_quote_disagreements(reports: list[CriticReport]) -> list[Disagreement]:
    """Detect missed_high_severity and polarity_conflict across critics by quote."""
    all_critic_ids = [r.critic_id for r in reports]
    # Map normalized_quote -> list of (critic_id, FlaggedIssue)
    by_quote: dict[str, list[tuple[str, FlaggedIssue]]] = defaultdict(list)
    critic_quotes: dict[str, set[str]] = {}

    for report in reports:
        seen_for_critic: set[str] = set()
        for issue in report.issues:
            norm = _normalize_quote(issue.quote)
            if not norm:
                continue
            by_quote[norm].append((report.critic_id, issue))
            seen_for_critic.add(norm)
        critic_quotes[report.critic_id] = seen_for_critic

    disagreements: list[Disagreement] = []
    for norm_quote, entries in by_quote.items():
        high_entries = [(cid, iss) for cid, iss in entries if iss.severity >= 4]
        low_entries = [(cid, iss) for cid, iss in entries if iss.severity <= 2]

        # Trigger 2: missed_high_severity (flagged severity>=4 by A, not flagged at all by B)
        if high_entries:
            missing_critics = [
                cid for cid in all_critic_ids if norm_quote not in critic_quotes[cid]
            ]
            if missing_critics:
                flagging_critics = sorted({cid for cid, _ in high_entries})
                evidence = [iss for _, iss in high_entries]
                disagreements.append(
                    Disagreement(
                        disagreement_type="missed_high_severity",
                        dimension=evidence[0].dimension,
                        involved_critics=sorted(set(flagging_critics + missing_critics)),
                        evidence=evidence,
                        detail=(
                            f"High-severity issue on quote '{evidence[0].quote}' flagged by "
                            f"{flagging_critics} but missed by {missing_critics}."
                        ),
                    )
                )

        # Trigger 3: polarity_conflict (opposing pass/fail severity >=4 vs <=2 on same quote)
        if high_entries and low_entries:
            high_critics = {cid for cid, _ in high_entries}
            low_critics = {cid for cid, _ in low_entries}
            if high_critics != low_critics or len(high_critics | low_critics) >= 2:
                evidence = [iss for _, iss in high_entries + low_entries]
                involved = sorted(high_critics | low_critics)
                disagreements.append(
                    Disagreement(
                        disagreement_type="polarity_conflict",
                        dimension=high_entries[0][1].dimension,
                        involved_critics=involved,
                        evidence=evidence,
                        detail=(
                            f"Polarity conflict on quote '{high_entries[0][1].quote}': "
                            f"severity>=4 from {sorted(high_critics)} vs "
                            f"severity<=2 from {sorted(low_critics)}."
                        ),
                    )
                )

    return disagreements


def detect(reports: list[CriticReport]) -> list[Disagreement]:
    """Detect score_spread, missed_high_severity, and polarity_conflict across reports."""
    if len(reports) < 2:
        return []
    return _detect_score_spread(reports) + _detect_quote_disagreements(reports)
