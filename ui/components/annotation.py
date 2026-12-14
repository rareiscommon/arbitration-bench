"""Pure HTML inline annotation renderer and Streamlit display helper (no JS/React)."""

import html

from src.schemas import FlaggedIssue

_VALID_STATUSES = frozenset({"confirmed", "dismissed", "validated"})

_ANNOTATION_CSS = """
<style>
.ab-annotated-box {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.9375rem;
    line-height: 1.65;
    padding: 1rem;
    border: 1px solid #E5E7EB;
    border-radius: 6px;
    background: #FFFFFF;
    color: #111827;
    white-space: pre-wrap;
}
.ab-annotated-box span.confirmed {
    background-color: #FEE2E2;
    border-bottom: 2px solid #DC2626;
    padding: 1px 3px;
    border-radius: 3px;
}
.ab-annotated-box span.dismissed {
    background-color: #FEF3C7;
    border-bottom: 2px solid #D97706;
    padding: 1px 3px;
    border-radius: 3px;
}
.ab-annotated-box span.validated {
    background-color: #D1FAE5;
    border-bottom: 2px solid #059669;
    padding: 1px 3px;
    border-radius: 3px;
}
</style>
"""


def _extract_issue_fields(item: dict | FlaggedIssue) -> tuple[str, str, str]:
    if isinstance(item, FlaggedIssue):
        return item.quote, "confirmed", f"[{item.dimension} | sev {item.severity}] {item.description}"
    inner = item.get("issue", item) if isinstance(item, dict) else {}
    quote = str(inner.get("quote", "") or item.get("quote", ""))
    status = str(item.get("status", "confirmed"))
    if status not in _VALID_STATUSES:
        status = "confirmed"
    dim = inner.get("dimension", "accuracy")
    sev = inner.get("severity", "")
    desc = inner.get("description", "") or item.get("reasoning", "")
    title = f"[{dim} | sev {sev}] {desc}".strip()
    return quote, status, title


def render_annotated_html(candidate_text: str, issues: list[dict | FlaggedIssue]) -> str:
    """Wrap matched issue quotes in <span class='confirmed|dismissed|validated'>."""
    spans: list[tuple[int, int, str, str]] = []
    for item in issues:
        quote, status, title = _extract_issue_fields(item)
        if not quote:
            continue
        idx = candidate_text.find(quote)
        if idx == -1:
            continue
        spans.append((idx, idx + len(quote), status, title))

    spans.sort(key=lambda s: (s[0], -(s[1] - s[0])))

    parts: list[str] = []
    cursor = 0
    for start, end, status, title in spans:
        if start < cursor:
            continue
        if start > cursor:
            parts.append(html.escape(candidate_text[cursor:start]))
        parts.append(
            f'<span class="{status}" title="{html.escape(title, quote=True)}">'
            f"{html.escape(candidate_text[start:end])}</span>"
        )
        cursor = end

    if cursor < len(candidate_text):
        parts.append(html.escape(candidate_text[cursor:]))

    return "".join(parts)


def display_annotated_text(candidate_text: str, issues: list[dict | FlaggedIssue]) -> None:
    """Render annotated candidate HTML inside Streamlit."""
    import streamlit as st

    body_html = render_annotated_html(candidate_text, issues)
    st.markdown(
        f'{_ANNOTATION_CSS}<div class="ab-annotated-box">{body_html}</div>',
        unsafe_allow_html=True,
    )
