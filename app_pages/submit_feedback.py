from datetime import datetime

import streamlit as st

from agent import process_feedback
from data_store import FeedbackStore
from ui import build_feedback_record, render_page_header


st.session_state.setdefault("submit_customer_id", "")

render_page_header(
    "Capture a customer signal",
    "Analyze feedback with Groq and retain it in Hindsight.",
    "Feedback intake",
)

with st.form("submit_feedback", border=True):
    feedback = st.text_area(
        "Customer feedback",
        height=160,
        placeholder="Describe the customer's experience...",
    )
    source_column, customer_column = st.columns(2)
    with source_column:
        source = st.selectbox(
            "Feedback channel",
            ["Website", "Email", "Support", "Social Media", "Survey", "Manual"],
        )
    with customer_column:
        customer_id = st.text_input(
            "Customer ID",
            placeholder="e.g. customer001",
            key="submit_customer_id",
        )
    submitted = st.form_submit_button(
        "Analyze and remember feedback",
        type="primary",
        icon=":material/psychology:",
        width="stretch",
    )

if submitted:
    if not feedback.strip():
        st.warning("Please enter customer feedback.")
    else:
        with st.spinner("Analyzing feedback and updating Hindsight memory..."):
            try:
                result = process_feedback(
                    feedback,
                    source,
                    customer_id or "anonymous",
                )
                created_at = datetime.now().isoformat(timespec="seconds")
                record = build_feedback_record(
                    feedback,
                    source,
                    customer_id or "anonymous",
                    result["analysis"],
                    created_at,
                )
                FeedbackStore().save_feedback(record)
                st.session_state.feedback_history.append(record)

                st.success("Feedback analyzed, stored locally, and retained in Hindsight.")

                analysis = result["analysis"]
                sentiment_column, category_column, urgency_column = st.columns(3)
                with sentiment_column:
                    st.metric("Sentiment", analysis.get("sentiment"))
                with category_column:
                    st.metric("Category", analysis.get("category"))
                with urgency_column:
                    st.metric("Urgency", analysis.get("urgency"))

                st.subheader("AI analysis")
                st.markdown(f"**Theme:** {analysis.get('theme')}")
                st.write(analysis.get("summary"))
                st.info(
                    f"Recommended action: {analysis.get('suggested_action')}",
                    icon=":material/lightbulb:",
                )

                st.subheader("Related Hindsight memories")
                if result.get("historical_feedback"):
                    for item in result["historical_feedback"]:
                        st.markdown(f"- {item['text']}")
                else:
                    st.caption("Hindsight returned no related memories.")
            except Exception as error:
                st.error(f"Feedback processing failed: {error}")
