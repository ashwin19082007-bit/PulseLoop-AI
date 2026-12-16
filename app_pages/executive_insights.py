import streamlit as st

from analyzer import generate_executive_insights
from ui import render_page_header


render_page_header(
    "Executive insights",
    "AI-generated priorities grounded only in persisted feedback and updates.",
    "Leadership brief",
)

if not st.session_state.feedback_history:
    st.info("Add stored feedback before generating executive insights.")
    st.stop()

st.caption(
    "Insights are generated from the records currently stored by PulseLoop. "
    "They do not establish causality."
)

if st.button(
    "Generate executive brief",
    type="primary",
    icon=":material/auto_awesome:",
):
    with st.spinner("Generating an evidence-grounded executive brief..."):
        try:
            insights = generate_executive_insights(
                st.session_state.feedback_history,
                st.session_state.product_updates,
            )

            st.subheader("Executive summary")
            st.write(insights.get("executive_summary", ""))

            findings_column, actions_column = st.columns(2)
            with findings_column:
                st.subheader("Key findings")
                for finding in insights.get("key_findings", []):
                    st.markdown(f"- {finding}")

            with actions_column:
                st.subheader("Recommended actions")
                for action in insights.get("recommended_actions", []):
                    st.markdown(f"- {action}")

            st.subheader("Risks and evidence gaps")
            for risk in insights.get("risks", []):
                st.markdown(f"- {risk}")
        except Exception as error:
            st.error(f"Executive insights failed: {error}")
