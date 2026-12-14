"""Side-by-side Critic Comparison page."""

import streamlit as st

from src.storage import VerdictStore

st.set_page_config(page_title="Critic Comparison — Arbitration Bench", layout="wide")
st.title("Critic Comparison")

store = VerdictStore("results/verdicts.db", "results/traces")
recent = store.list_recent_verdicts(limit=50)

if not recent:
    st.info("No stored verdicts yet. Run a Single Verdict or Batch evaluation first.")
else:
    verdict_ids = [item["verdict_id"] for item in recent]
    selected_id = st.selectbox("Select Verdict ID", verdict_ids)
    record = store.get_verdict(selected_id)

    if record is not None:
        reports = record.get("critic_reports", [])
        disagreements = record.get("disagreements", [])

        if disagreements:
            st.warning(f"{len(disagreements)} disagreement(s) detected across critics.")
            for dis in disagreements:
                st.markdown(
                    f"<div style='background:#FFEDD5;padding:8px;border-left:4px solid #EA580C;margin-bottom:6px;'>"
                    f"<strong>{dis['disagreement_type']}</strong> ({dis['dimension']}): {dis['detail']}"
                    f"</div>",
                    unsafe_allow_html=True,
                )
        else:
            st.markdown(
                "<div style='background:#D1FAE5;padding:8px;border-left:4px solid #059669;margin-bottom:6px;'>"
                "All critics agreed (zero disagreements detected)."
                "</div>",
                unsafe_allow_html=True,
            )

        if reports:
            cols = st.columns(len(reports))
            for col, report in zip(cols, reports):
                with col:
                    st.subheader(report["critic_id"])
                    st.caption(report["model_name"])
                    st.metric("Accuracy", report["accuracy_score"])
                    st.metric("Logic", report["logic_score"])
                    st.metric("Completeness", report["completeness_score"])
                    st.metric("Self-Confidence", f"{report['self_confidence']:.2f}")
                    st.markdown("**Flagged Issues**")
                    if not report.get("issues"):
                        st.write("None")
                    for iss in report.get("issues", []):
                        st.write(
                            f"- [{iss['dimension']} | sev {iss['severity']}] "
                            f"`{iss['quote']}`: {iss['description']}"
                        )
