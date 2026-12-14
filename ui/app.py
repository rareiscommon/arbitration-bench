"""Streamlit entry point for the Arbitration Bench Verdict Explorer."""

import streamlit as st

st.set_page_config(page_title="Arbitration Bench", layout="wide")

st.sidebar.title("Arbitration Bench")
st.sidebar.markdown(
    """
**Navigation**
- **1 Single Verdict** — Run arbitration and inspect inline annotations
- **2 Batch** — Evaluate multiple candidate outputs in a sortable table
- **3 Critic Comparison** — Compare per-critic scores and disagreements
- **4 Analytics** — View overrule rates, failure types, latency, and cost
"""
)

st.title("Arbitration Bench")
st.markdown(
    """
A reproducible multi-agent evaluation system that audits LLM-generated outputs for
factual accuracy, logical consistency, and completeness, resolves inter-critic
disagreements through an anonymized, order-randomized adjudicator, and tracks
calibration, overrule rates, and cost.

Select a page from the sidebar to evaluate single outputs, run batches, inspect
critic disagreements, or review aggregate analytics.
"""
)
