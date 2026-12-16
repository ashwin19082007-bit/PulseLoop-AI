import pandas as pd
import streamlit as st

from data_store import FeedbackStore
from intelligence_lab import (
    build_customer_timeline_rows,
    calculate_what_if,
    churn_risk_radar,
    customer_timeline,
    feedback_without_customer_id,
    fix_priority_engine,
    issue_dna,
)
from ui import render_data_source_note, render_page_header


render_page_header(
    "Intelligence Lab",
    "Advanced analysis built from stored feedback and product updates.",
    "Predictive-style decision support",
)
render_data_source_note()

records = st.session_state.feedback_history
updates = st.session_state.product_updates
customer_associations = FeedbackStore().load_product_update_customer_ids()

issue_tab, radar_tab, priority_tab, timeline_tab, scenario_tab = st.tabs(
    [
        "Issue DNA",
        "Churn radar",
        "Fix priority",
        "Customer timeline",
        "What-if lab",
    ]
)

with issue_tab:
    if not records:
        st.info("Add feedback to use Issue DNA.")
    else:
        st.subheader("Issue DNA")
        st.caption(
            "Groups differently worded feedback by related theme and text similarity."
        )
        issue_groups = issue_dna(records)
        issue_rows = [
            {
                "Issue": issue["issue"],
                "Unique feedback": issue["record_count"],
                "Affected customers": issue["customer_count"],
            }
            for issue in issue_groups
        ]
        st.dataframe(
            pd.DataFrame(issue_rows),
            hide_index=True,
            alt="Issue DNA groups with feedback and customer counts",
        )
        for issue in issue_groups:
            with st.expander(
                f'{issue["issue"]} · {issue["record_count"]} feedback records'
            ):
                for record in issue["records"]:
                    st.markdown(f"- {record['feedback']}")

with radar_tab:
    if not records:
        st.info("Add feedback to use the Churn Early-Warning Radar.")
    else:
        st.subheader("Churn Early-Warning Radar")
        st.warning(
            "Risk signals indicate repeated negative or high-urgency feedback. "
            "They are not proven churn predictions.",
            icon=":material/monitoring:",
        )
        risks = churn_risk_radar(records)
        if risks:
            risk_rows = [
                {
                    "Customer": risk["customer_id"],
                    "Risk signal": risk["signal"],
                    "Risk score": risk["risk_score"],
                    "Feedback records": risk["record_count"],
                    "Negative": risk["negative_count"],
                    "High urgency": risk["high_urgency_count"],
                    "Latest feedback": risk["latest_feedback_date"],
                }
                for risk in risks
            ]
            st.dataframe(
                pd.DataFrame(risk_rows),
                column_config={
                    "Risk score": st.column_config.ProgressColumn(
                        "Risk score",
                        min_value=0,
                        max_value=100,
                    ),
                    "Latest feedback": st.column_config.DatetimeColumn(
                        "Latest feedback",
                        format="MMM DD, YYYY",
                    ),
                },
                hide_index=True,
                alt="Customer churn risk signals based on repeated negative feedback",
            )
        else:
            st.info("No customer currently meets the repeated-risk criteria.")

with priority_tab:
    if not records:
        st.info("Add feedback to use the Fix Priority Engine.")
    else:
        st.subheader("Fix Priority Engine")
        st.caption(
            "Priority is a transparent weighted score: 30% frequency, 30% urgency, "
            "20% persistence, and 20% customer impact."
        )
        priorities = fix_priority_engine(records)
        priority_rows = [
            {
                "Issue": priority["issue"],
                "Priority score": priority["priority_score"],
                "Frequency": priority["frequency_score"],
                "Urgency": priority["urgency_score"],
                "Persistence": priority["persistence_score"],
                "Customer impact": priority["impact_score"],
                "Feedback": priority["record_count"],
                "Customers": priority["customer_count"],
            }
            for priority in priorities
        ]
        st.dataframe(
            pd.DataFrame(priority_rows),
            column_config={
                "Priority score": st.column_config.ProgressColumn(
                    "Priority score",
                    min_value=0,
                    max_value=100,
                ),
            },
            hide_index=True,
            alt="Issues ranked by frequency urgency persistence and customer impact",
        )

with timeline_tab:
    st.subheader("Customer Memory Timeline")
    customer_options = sorted(
        {
            str(record["customer_id"]).strip()
            for record in records
            if record.get("customer_id")
            and str(record["customer_id"]).strip()
        }
    )
    customer_selection_mode = st.segmented_control(
        "Customer selection",
        ["Existing customer", "Enter customer ID"],
        default="Existing customer" if customer_options else "Enter customer ID",
        key="intelligence_lab_customer_mode",
    )

    if customer_selection_mode == "Existing customer":
        if customer_options:
            selected_customer = st.selectbox(
                "Existing customer ID",
                customer_options,
                key="intelligence_lab_customer",
            )
        else:
            st.caption("No customer IDs are currently stored.")
            selected_customer = ""
    else:
        selected_customer = st.text_input(
            "Customer ID",
            placeholder="Enter a customer ID",
            key="intelligence_lab_customer_manual",
        ).strip()

    if not selected_customer:
        st.info("Select an existing customer or enter a customer ID.")
    else:
        timeline = customer_timeline(
            records,
            updates,
            selected_customer,
            customer_associations,
        )

        if timeline["feedback"]:
            st.caption(
                "Feedback and relevant product updates are shown in chronological order."
            )
            timeline_dataframe = pd.DataFrame(
                build_customer_timeline_rows(timeline)
            )
            st.dataframe(
                timeline_dataframe,
                column_config={
                    "Date": st.column_config.TextColumn("Date"),
                    "Summary": st.column_config.TextColumn("Summary", width="large"),
                    "Relationship": st.column_config.TextColumn(
                        "Update relationship"
                    ),
                },
                hide_index=True,
                alt=f"Feedback and product update timeline for {selected_customer}",
            )
        else:
            st.info(
                f"No feedback is stored for customer "
                f"`{selected_customer}`."
            )
            st.session_state["submit_customer_id"] = selected_customer
            st.page_link(
                "app_pages/submit_feedback.py",
                label="Add feedback for this customer",
                icon=":material/add_comment:",
            )

        missing_customer_records = feedback_without_customer_id(records)
        if missing_customer_records:
            with st.expander(
                f"Feedback without customer IDs · {len(missing_customer_records)} records"
            ):
                st.caption(
                    "These records are shown separately and are not assigned to any "
                    "customer."
                )
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "Date": record.get("date") or "Date unavailable",
                                "Theme": record.get("theme"),
                                "Summary": record.get("summary")
                                or record.get("feedback"),
                                "Source": record.get("source"),
                            }
                            for record in missing_customer_records
                        ]
                    ),
                    hide_index=True,
                    alt="Feedback records that do not have a customer ID",
                )

with scenario_tab:
    if not records:
        st.info("Add feedback to use the What-If Lab.")
    else:
        st.subheader("What-If Lab")
        st.warning(
            "Scenario outputs are hypothetical estimates based on current stored "
            "records. They are not actual outcomes or forecasts.",
            icon=":material/science:",
        )
        issue_groups = issue_dna(records)
        issue_options = [issue["issue"] for issue in issue_groups]
        selected_issue = st.selectbox(
            "Issue",
            issue_options,
            key="intelligence_lab_issue",
        )
        reduction = st.slider(
            "Assumed issue reduction",
            min_value=0,
            max_value=100,
            value=25,
            step=5,
            format="%d%%",
            key="intelligence_lab_reduction",
        )
        selected_records = next(
            issue["records"]
            for issue in issue_groups
            if issue["issue"] == selected_issue
        )
        estimate = calculate_what_if(selected_records, reduction)

        metric_column, customer_column, urgency_column = st.columns(3)
        with metric_column:
            st.metric(
                "Estimated negative feedback reduction",
                estimate["estimated_feedback_reduction"],
                border=True,
            )
        with customer_column:
            st.metric(
                "Estimated affected customer reduction",
                estimate["estimated_customer_reduction"],
                border=True,
            )
        with urgency_column:
            st.metric(
                "Estimated high-urgency negative feedback reduction",
                estimate["estimated_high_urgency_reduction"],
                border=True,
            )

        st.caption(
            f"Based on {estimate['current_feedback_records']} current negative "
            "feedback records, "
            f"{estimate['current_affected_customers']} affected customers, and "
            f"{estimate['current_high_urgency_records']} high-urgency negative "
            "records."
        )
