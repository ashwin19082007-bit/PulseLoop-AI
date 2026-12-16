import streamlit as st

from analyzer import generate_product_roadmap
from data_store import FeedbackStore
from roadmap_generator import (
    build_observed_facts,
    has_sufficient_roadmap_evidence,
    validate_roadmap_response,
)
from ui import render_data_source_note, render_page_header


render_page_header(
    "AI Product Roadmap Generator",
    "Turn persisted feedback evidence into cautious roadmap proposals.",
    "Evidence-grounded recommendations",
)
render_data_source_note()

st.warning(
    "Roadmap recommendations are AI-generated proposals, not confirmed product "
    "decisions. Expected impact is not guaranteed.",
    icon=":material/route:",
)

store = FeedbackStore()
records = st.session_state.feedback_history
product_updates = st.session_state.product_updates

if not records:
    st.info("Add feedback before generating a product roadmap.")
    st.stop()

observed_facts = build_observed_facts(records, product_updates)

st.subheader("Observed facts")
fact_column, customer_column, update_column = st.columns(3)
with fact_column:
    st.metric(
        "Feedback records",
        observed_facts["feedback_record_count"],
        border=True,
    )
with customer_column:
    st.metric(
        "Affected customers",
        observed_facts["affected_customer_count"],
        border=True,
    )
with update_column:
    st.metric(
        "Product updates",
        observed_facts["product_update_count"],
        border=True,
    )

st.caption(
    "Resolution status cannot be determined from the existing feedback schema: "
    f"{observed_facts['resolution_status']}."
)

if not has_sufficient_roadmap_evidence(records):
    st.info(
        "Insufficient evidence: at least two distinct feedback records are "
        "required before roadmap recommendations can be generated."
    )
    st.stop()

if st.button(
    "Generate roadmap recommendations",
    type="primary",
    icon=":material/auto_awesome:",
):
    with st.spinner("Generating evidence-grounded roadmap proposals..."):
        try:
            response = generate_product_roadmap(
                records,
                product_updates,
                observed_facts,
            )
            result = validate_roadmap_response(response, records)

            st.subheader("AI roadmap proposals")
            for index, recommendation in enumerate(
                result["recommendations"],
                start=1,
            ):
                with st.container(border=True):
                    st.markdown(
                        f"### {index}. {recommendation['feature_or_improvement']}"
                    )
                    st.caption(
                        f"Priority: {recommendation['priority']} · "
                        f"Effort: {recommendation['implementation_effort']} · "
                        f"AI confidence: {recommendation['ai_confidence']}"
                    )
                    st.markdown(
                        f"**Problem addressed:** "
                        f"{recommendation['problem_addressed']}"
                    )
                    st.markdown(
                        f"**Evidence summary:** "
                        f"{recommendation['evidence_summary']}"
                    )
                    st.markdown(
                        f"**Expected customer impact:** "
                        f"{recommendation['expected_customer_impact']}"
                    )
                    st.markdown(
                        f"**Suggested timeframe:** "
                        f"{recommendation['suggested_timeframe']}"
                    )

                    st.markdown("**Supporting feedback records**")
                    for record in recommendation["supporting_records"]:
                        with st.expander(
                            f"Feedback #{record['id']} · "
                            f"{record.get('theme', 'Unknown theme')}"
                        ):
                            st.write(record["feedback"])
                            st.caption(
                                f'{record.get("sentiment", "Unknown")} · '
                                f'{record.get("urgency", "Unknown")}'
                            )
        except ValueError as error:
            st.error(f"Roadmap analysis rejected: {error}")
        except Exception as error:
            st.error(f"Roadmap generation failed: {error}")
