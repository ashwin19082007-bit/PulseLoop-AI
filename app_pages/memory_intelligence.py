import streamlit as st

from agent import generate_feedback_insights
from memory import search_feedback
from memory_presentation import group_recall_by_theme
from ui import render_page_header


render_page_header(
    "Historical intelligence",
    "Use actual Hindsight recall and reflection to understand long-term patterns.",
    "Hindsight memory",
)

analysis_type = st.segmented_control(
    "Analysis",
    ["Recurring complaints", "Changes over time"],
    default="Recurring complaints",
    key="memory_analysis_type",
)

default_question = (
    "What recurring complaints appear across stored customer feedback?"
    if analysis_type == "Recurring complaints"
    else "What changes over time are visible in customer feedback?"
)
question = st.text_area(
    "Question for Hindsight",
    value=default_question,
    height=110,
)

if st.button(
    "Generate Hindsight intelligence",
    type="primary",
    icon=":material/psychology:",
):
    if not question.strip():
        st.warning("Please enter a question.")
    else:
        with st.spinner("Recalling and reflecting across Hindsight memory..."):
            try:
                recalled = search_feedback(question)
                answer = generate_feedback_insights(question)

                st.subheader("Hindsight recall")
                grouped_recall = group_recall_by_theme(
                    recalled,
                    st.session_state.feedback_history,
                )
                if grouped_recall:
                    for group in grouped_recall:
                        issue_type = (
                            "Recurring issue"
                            if group["recurring"]
                            else "Unrelated issue"
                        )
                        badge_color = "violet" if group["recurring"] else "gray"
                        with st.container(border=True):
                            st.markdown(
                                f"**{group['theme']}** "
                                f":{badge_color}-badge[{issue_type}]"
                            )
                            st.caption(
                                f"{group['record_count']} unique feedback "
                                f"record(s) · {group['customer_count']} affected "
                                "customer(s)"
                            )
                            for item in group["records"]:
                                st.markdown(f"- {item['text']}")
                else:
                    st.caption("Hindsight returned no recalled memories.")

                st.subheader("Hindsight reflection")
                st.markdown(answer)
            except Exception as error:
                st.error(f"Memory analysis failed: {error}")

st.subheader("Recent stored feedback")
if st.session_state.feedback_history:
    for record in reversed(st.session_state.feedback_history[-5:]):
        with st.expander(record["theme"]):
            st.write(record["feedback"])
            st.caption(
                f'{record["sentiment"]} · {record["source"]} · {record["date"]}'
            )
else:
    st.info("No feedback has been stored yet.")
