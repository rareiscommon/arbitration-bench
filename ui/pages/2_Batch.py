"""Batch evaluation page."""

import asyncio
import uuid

import pandas as pd
import streamlit as st

from src.config import load_adjudicator, load_panel
from src.graph import run_arbitration
from src.providers import get_provider
from src.storage import VerdictStore

st.set_page_config(page_title="Batch — Arbitration Bench", layout="wide")
st.title("Batch Arbitration")

config_path = st.selectbox(
    "Panel Configuration",
    [
        "configs/heterogeneous.yaml",
        "configs/homogeneous.yaml",
        "configs/single_critic.yaml",
    ],
)
prompt = st.text_area("Shared Prompt", height=100, placeholder="Enter the shared prompt...")
candidates_raw = st.text_area(
    "Candidate Outputs (one per line)",
    height=200,
    placeholder="Candidate output 1\nCandidate output 2",
)
seed = st.number_input("Seed", min_value=0, value=42, step=1)

if st.button("Run Batch", type="primary"):
    lines = [line.strip() for line in candidates_raw.splitlines() if line.strip()]
    if not prompt.strip() or not lines:
        st.warning("Provide a shared prompt and at least one candidate line.")
    else:
        panel = load_panel(config_path)
        adj = load_adjudicator(panel["adjudicator_config"])
        provider = get_provider()
        store = VerdictStore("results/verdicts.db", "results/traces")
        run_id = f"batch-ui-{uuid.uuid4().hex[:10]}"

        rows: list[dict] = []
        progress = st.progress(0.0)
        for idx, candidate in enumerate(lines):
            state = asyncio.run(
                run_arbitration(
                    prompt=prompt,
                    candidate_output=candidate,
                    panel_config=panel,
                    adj_config=adj,
                    seed=int(seed),
                    provider=provider,
                )
            )
            verdict = state["verdict"]
            if verdict is not None:
                store.save_verdict(
                    run_id=run_id,
                    panel_config_name=panel["name"],
                    sample_id=f"{run_id}-{idx}",
                    prompt=prompt,
                    candidate_output=candidate,
                    verdict=verdict,
                    critic_reports=state.get("critic_reports", []),
                    critic_failures=state.get("critic_failures", []),
                    disagreements=state.get("disagreements", []),
                    routing_path=state.get("routing_path", "adjudicate"),
                    metadata={"seed": int(seed), "config_path": config_path},
                )
                reports = state.get("critic_reports", [])
                latency_ms = sum(r.latency_ms for r in reports) + float(
                    verdict.metadata.get("latency_ms", 0.0)
                )
                cost_usd = sum(
                    float(r.token_usage.get("cost_usd", 0.0)) for r in reports
                ) + float(verdict.metadata.get("cost_usd", 0.0))
                rows.append(
                    {
                        "excerpt": candidate[:80],
                        "overall_score": verdict.overall_score,
                        "issue_count": len(verdict.confirmed_issues),
                        "confidence": verdict.calibrated_confidence,
                        "latency": round(latency_ms, 2),
                        "cost": round(cost_usd, 6),
                    }
                )
            progress.progress((idx + 1) / len(lines))

        st.dataframe(pd.DataFrame(rows), use_container_width=True)
