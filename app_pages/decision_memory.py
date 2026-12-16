import pandas as pd
import streamlit as st

from data_store import FeedbackStore
from decision_memory import validate_decision_input
from memory import store_decision
from ui import render_page_header


render_page_header(
    "Decision Memory",
    "Record and review product decisions with explicit evidence links.",
    "Authoritative SQLite decisions",
)

store = FeedbackStore()
feedback_records = store.load_feedback()
product_updates = store.load_product_updates()
decisions = store.load_decisions()

st.caption(
    "SQLite is the authoritative source. Hindsight synchronization is "
    "supplementary and does not replace saved decisions."
)

feedback_options = {
    f"Feedback #{record['id']} · {record['theme']}": record["id"]
    for record in feedback_records
}
update_options = {
    f"Update #{update['id']} · {update['date']} · {update['theme']}": update["id"]
    for update in product_updates
}

st.subheader("Create a decision")
with st.form("create_decision", border=True):
    title = st.text_input("Decision title")
    description = st.text_area("Decision description", height=110)
    rationale = st.text_area("Rationale", height=110)
    decision_date = st.date_input("Decision date")
    status = st.selectbox(
        "Status",
        ["Proposed", "Approved", "In Progress", "Completed", "Reversed", "Deferred"],
    )
    selected_feedback = st.multiselect(
        "Supporting feedback",
        list(feedback_options),
        help="Only existing SQLite feedback records can be linked.",
    )
    selected_updates = st.multiselect(
        "Related product updates",
        list(update_options),
        help="Only existing SQLite product updates can be linked.",
    )
    outcome_notes = st.text_area(
        "Outcome notes (optional)",
        height=90,
    )
    create_submitted = st.form_submit_button(
        "Save decision",
        type="primary",
        icon=":material/save:",
        width="stretch",
    )

if create_submitted:
    try:
        decision, feedback_ids, update_ids = validate_decision_input(
            {
                "title": title,
                "description": description,
                "rationale": rationale,
                "decision_date": str(decision_date),
                "status": status,
                "outcome_notes": outcome_notes,
            },
            [feedback_options[label] for label in selected_feedback],
            [update_options[label] for label in selected_updates],
        )
        decision_id = store.save_decision(
            decision,
            feedback_ids,
            update_ids,
        )
        decision["id"] = decision_id
        st.success("Decision saved to SQLite.")
        try:
            store_decision(decision, feedback_ids, update_ids)
            st.caption("Hindsight synchronization: succeeded.")
        except Exception as error:
            st.warning(
                "Decision saved in SQLite, but Hindsight synchronization failed. "
                f"Reason: {error}"
            )
        st.rerun()
    except ValueError as error:
        st.error(f"Decision was not saved: {error}")
    except Exception as error:
        st.error(f"Decision save failed: {error}")

st.subheader("Saved decisions")
if not decisions:
    st.info("No decisions have been recorded yet.")
    st.stop()

decision_labels = {
    f"#{decision['id']} · {decision['decision_date']} · {decision['title']}": decision
    for decision in decisions
}
selected_label = st.selectbox(
    "Decision",
    list(decision_labels),
    key="decision_memory_selected",
)
selected_decision = decision_labels[selected_label]

st.markdown(f"### {selected_decision['title']}")
st.caption(
    f"{selected_decision['decision_date']} · {selected_decision['status']}"
)
st.markdown(f"**Description:** {selected_decision['description']}")
st.markdown(f"**Rationale:** {selected_decision['rationale']}")
if selected_decision["outcome_notes"]:
    st.markdown(f"**Outcome notes:** {selected_decision['outcome_notes']}")

feedback_lookup = {record["id"]: record for record in feedback_records}
update_lookup = {update["id"]: update for update in product_updates}

linked_feedback = [
    feedback_lookup[feedback_id]
    for feedback_id in selected_decision["feedback_ids"]
    if feedback_id in feedback_lookup
]
linked_updates = [
    update_lookup[update_id]
    for update_id in selected_decision["product_update_ids"]
    if update_id in update_lookup
]

if linked_feedback:
    st.markdown("**Supporting feedback**")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Feedback ID": record["id"],
                    "Date": record.get("date") or "Date unavailable",
                    "Theme": record.get("theme"),
                    "Sentiment": record.get("sentiment"),
                    "Urgency": record.get("urgency"),
                    "Feedback": record["feedback"],
                }
                for record in linked_feedback
            ]
        ),
        hide_index=True,
        alt="Feedback supporting the selected decision",
    )
else:
    st.caption("No supporting feedback is linked.")

if linked_updates:
    st.markdown("**Related product updates**")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Update ID": update["id"],
                    "Date": update["date"],
                    "Theme": update["theme"],
                    "Update": update["update"],
                }
                for update in linked_updates
            ]
        ),
        hide_index=True,
        alt="Product updates linked to the selected decision",
    )
else:
    st.caption("No product updates are linked.")

with st.expander("Edit decision", icon=":material/edit:"):
    with st.form("edit_decision", border=False):
        edit_title = st.text_input(
            "Decision title",
            value=selected_decision["title"],
        )
        edit_description = st.text_area(
            "Decision description",
            value=selected_decision["description"],
            height=110,
        )
        edit_rationale = st.text_area(
            "Rationale",
            value=selected_decision["rationale"],
            height=110,
        )
        edit_date = st.date_input(
            "Decision date",
            value=pd.to_datetime(selected_decision["decision_date"]).date(),
        )
        edit_status = st.selectbox(
            "Status",
            ["Proposed", "Approved", "In Progress", "Completed", "Reversed", "Deferred"],
            index=[
                "Proposed",
                "Approved",
                "In Progress",
                "Completed",
                "Reversed",
                "Deferred",
            ].index(selected_decision["status"]),
        )
        edit_feedback_labels = st.multiselect(
            "Supporting feedback",
            list(feedback_options),
            default=[
                label
                for label, feedback_id in feedback_options.items()
                if feedback_id in selected_decision["feedback_ids"]
            ],
        )
        edit_update_labels = st.multiselect(
            "Related product updates",
            list(update_options),
            default=[
                label
                for label, update_id in update_options.items()
                if update_id in selected_decision["product_update_ids"]
            ],
        )
        edit_outcome_notes = st.text_area(
            "Outcome notes (optional)",
            value=selected_decision["outcome_notes"],
            height=90,
        )
        edit_submitted = st.form_submit_button(
            "Save changes",
            type="primary",
            icon=":material/save:",
        )

    if edit_submitted:
        try:
            decision, feedback_ids, update_ids = validate_decision_input(
                {
                    "title": edit_title,
                    "description": edit_description,
                    "rationale": edit_rationale,
                    "decision_date": str(edit_date),
                    "status": edit_status,
                    "outcome_notes": edit_outcome_notes,
                    "created_at": selected_decision["created_at"],
                },
                [feedback_options[label] for label in edit_feedback_labels],
                [update_options[label] for label in edit_update_labels],
            )
            store.update_decision(
                selected_decision["id"],
                decision,
                feedback_ids,
                update_ids,
            )
            decision["id"] = selected_decision["id"]
            st.success("Decision updated in SQLite.")
            try:
                store_decision(decision, feedback_ids, update_ids)
                st.caption("Hindsight synchronization: succeeded.")
            except Exception as error:
                st.warning(
                    "Decision updated in SQLite, but Hindsight synchronization "
                    f"failed. Reason: {error}"
                )
            st.rerun()
        except ValueError as error:
            st.error(f"Decision was not updated: {error}")
        except Exception as error:
            st.error(f"Decision update failed: {error}")

with st.expander("Delete decision", icon=":material/delete:"):
    st.warning(
        "Deleting a decision removes its SQLite links. Feedback and product "
        "updates are never deleted.",
        icon=":material/info:",
    )
    confirm_delete = st.checkbox(
        "I confirm deletion of this decision",
        key="decision_delete_confirm",
    )
    if st.button(
        "Delete decision",
        type="secondary",
        disabled=not confirm_delete,
        icon=":material/delete:",
    ):
        try:
            store.delete_decision(selected_decision["id"])
            st.success(
                "Decision deleted from SQLite. Historical Hindsight memory "
                "may remain."
            )
            st.rerun()
        except Exception as error:
            st.error(f"Decision deletion failed: {error}")
