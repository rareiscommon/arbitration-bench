"""Single Verdict evaluation page with inline quote annotations."""

import asyncio
import uuid

import streamlit as st

from src.config import load_adjudicator, load_panel
from src.graph import run_arbitration
from src.providers import get_provider
from src.storage import VerdictStore
from ui.components.annotation import display_annotated_text

st.set_page_config(page_title="Single Verdict — Arbitration Bench", layout="wide")
st.title("Single Verdict")

config_path = st.selectbox(
    "Panel Configuration",
    [
        "configs/heterogeneous.yaml",
        "configs/homogeneous.yaml",
        "configs/single_critic.yaml",
    ],
)
prompt = st.text_area("User Prompt", height=120, placeholder="Enter the prompt...")
candidate_output = st.text_area(
    "Candidate Output", height=180, placeholder="Enter the candidate LLM output..."
)
seed = st.number_input("Seed", min_value=0, value=42, step=1)

if st.button("Run Arbitration", type="primary"):
    if not prompt.strip() or not candidate_output.strip():
        st.warning("Both Prompt and Candidate Output are required.")
    else:
        panel = load_panel(config_path)
        adj = load_adjudicator(panel["adjudicator_config"])
        provider = get_provider()
        with st.spinner("Running multi-critic arbitration..."):
            state = asyncio.run(
                run_arbitration(
                    prompt=prompt,
                    candidate_output=candidate_output,
                    panel_config=panel,
                    adj_config=adj,
                    seed=int(seed),
                    provider=provider,
                )
            )
        verdict = state["verdict"]
        if verdict is not None:
            store = VerdictStore("results/verdicts.db", "results/traces")
            verdict_id = store.save_verdict(
                run_id=f"ui-{uuid.uuid4().hex[:10]}",
                panel_config_name=panel["name"],
                sample_id=None,
                prompt=prompt,
                candidate_output=candidate_output,
                verdict=verdict,
                critic_reports=state.get("critic_reports", []),
                critic_failures=state.get("critic_failures", []),
                disagreements=state.get("disagreements", []),
                routing_path=state.get("routing_path", "adjudicate"),
                metadata={"seed": int(seed), "config_path": config_path},
            )
            st.session_state["last_single_state"] = state
            st.session_state["last_single_candidate"] = candidate_output
            st.session_state["last_single_verdict_id"] = verdict_id

state = st.session_state.get("last_single_state")
if state and state.get("verdict") is not None:
    verdict = state["verdict"]
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Overall Score", f"{verdict.overall_score:.1f} / 10")
    col2.metric("Calibrated Confidence", f"{verdict.calibrated_confidence:.2f}")
    col3.metric("Flawed", "Yes" if verdict.is_hallucinated_or_flawed else "No")
    col4.metric("Routing Path", state.get("routing_path", ""))

    st.subheader("Annotated Candidate Output")
    annotated_issues: list[dict] = [
        {"status": "confirmed", "issue": iss.model_dump()}
        for iss in verdict.confirmed_issues
    ] + [
        {
            "status": "dismissed",
            "issue": item.get("issue", item) if isinstance(item, dict) else {},
            "reasoning": item.get("reasoning", "") if isinstance(item, dict) else "",
        }
        for item in verdict.dismissed_issues
    ]
    display_annotated_text(
        st.session_state.get("last_single_candidate", ""),
        annotated_issues,
    )

    if annotated_issues:
        st.subheader("Evidence Chain")
        labels = [
            f"[{i + 1}] {item['status'].upper()}: "
            f"{item['issue'].get('quote', '')[:60]}"
            for i, item in enumerate(annotated_issues)
        ]
        selected_idx = st.selectbox(
            "Select a marker to inspect its evidence chain",
            range(len(labels)),
            format_func=lambda idx: labels[idx],
        )
        chosen = annotated_issues[selected_idx]
        st.json(chosen)

    st.subheader("Executive Summary")
    st.write(verdict.executive_summary)
