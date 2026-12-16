import streamlit as st

from analyzer import analyze_root_cause
from intelligence_lab import issue_dna
from memory import search_feedback
from root_cause import has_sufficient_evidence, validate_root_cause_response
from ui import render_data_source_note, render_page_header


render_page_header(
    "Root Cause Detective",
    "Investigate possible underlying causes from persisted feedback.",
    "Evidence-grounded hypotheses",
)
render_data_source_note()

st.warning(
    "Root causes are hypotheses, not proven facts. Review every supporting "
    "record before taking action.",
    icon=":material/science:",
)

records = st.session_state.feedback_history
if not records:
    st.info("Add feedback before running the Root Cause Detective.")
    st.stop()

issue_groups = issue_dna(records)
issue_options = [issue["issue"] for issue in issue_groups]
selected_issue = st.selectbox(
    "Issue to investigate",
    issue_options,
    key="root_cause_issue",
)
selected_group = next(
    issue for issue in issue_groups if issue["issue"] == selected_issue
)
selected_records = selected_group["records"]

st.caption(
    f"{selected_group['record_count']} feedback records · "
    f"{selected_group['customer_count']} affected customer(s)"
)

if not has_sufficient_evidence(selected_records):
    st.info(
        "Insufficient evidence: this issue needs at least two distinct feedback "
        "records before a root-cause hypothesis can be generated."
    )
    st.stop()

if st.button(
    "Analyze possible root causes",
    type="primary",
    icon=":material/psychology:",
):
    with st.spinner("Analyzing persisted feedback with Groq..."):
        try:
            hindsight_context = []
            try:
                recalled = search_feedback(
                    f"Evidence for possible root cause of: {selected_issue}"
                )
                for item in recalled:
                    for chunk in item.get("chunk_text", []):
                        if any(
                            chunk.casefold() in record.get("feedback", "").casefold()
                            or record.get("feedback", "").casefold() in chunk.casefold()
                            for record in selected_records
                        ):
                            hindsight_context.append(chunk)
            except Exception:
                hindsight_context = []

            response = analyze_root_cause(
                selected_issue,
                selected_records,
                hindsight_context,
            )
            result = validate_root_cause_response(response, selected_records)

            st.subheader("Possible root-cause hypothesis")
            st.markdown(f"**Issue:** {result['issue']}")
            st.write(result["possible_root_cause"])
            st.badge(
                f"Confidence: {result['confidence']}",
                icon=":material/verified:",
            )

            st.subheader("Supporting evidence")
            for evidence in result["supporting_evidence"]:
                st.markdown(f"- {evidence}")

            st.subheader("Evidence gaps")
            for gap in result["evidence_gaps"]:
                st.markdown(f"- {gap}")

            st.subheader("Recommended investigation")
            for investigation in result["recommended_investigation"]:
                st.markdown(f"- {investigation}")

            st.subheader("Supporting feedback records")
            for record in result["supporting_records"]:
                with st.expander(
                    f"Feedback #{record['id']} · {record.get('theme', 'Unknown theme')}"
                ):
                    st.write(record["feedback"])
                    st.caption(
                        f'{record.get("sentiment", "Unknown")} · '
                        f'{record.get("urgency", "Unknown")} · '
                        f'{record.get("date", "Date unavailable")}'
                    )

            if hindsight_context:
                st.caption(
                    "Hindsight corroboration was matched to persisted feedback "
                    "and is not a separate source of record IDs."
                )
        except ValueError as error:
            st.error(f"Root-cause analysis rejected: {error}")
        except Exception as error:
            st.error(f"Root-cause analysis failed: {error}")
