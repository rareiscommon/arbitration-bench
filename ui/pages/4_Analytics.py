"""Aggregate Analytics page backed by VerdictStore.get_analytics()."""

import pandas as pd
import streamlit as st

from src.storage import VerdictStore

st.set_page_config(page_title="Analytics — Arbitration Bench", layout="wide")
st.title("Analytics")

store = VerdictStore("results/verdicts.db", "results/traces")
stats = store.get_analytics()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Verdict Count", stats["verdict_count"])
col2.metric("Disagreement Frequency", f"{stats['disagreement_frequency']:.2%}")
col3.metric("Mean Cost (USD)", f"${stats['mean_cost_usd']:.4f}")
col4.metric("Mean Latency (ms)", f"{stats['mean_latency_ms']:.1f}")

st.subheader("Overrule Rate per Critic")
overrules = stats.get("overrule_rate_per_critic", {})
if overrules:
    df_overrule = pd.DataFrame(
        {"critic_id": list(overrules.keys()), "overrule_rate": list(overrules.values())}
    ).set_index("critic_id")
    st.bar_chart(df_overrule)
else:
    st.info("No critic overrule data recorded yet.")

st.subheader("Failure-Type Distribution")
failures = stats.get("failure_type_distribution", {})
if failures:
    df_fail = pd.DataFrame(
        {"failure_type": list(failures.keys()), "count": list(failures.values())}
    ).set_index("failure_type")
    st.bar_chart(df_fail)
else:
    st.info("No confirmed failure types recorded yet.")
