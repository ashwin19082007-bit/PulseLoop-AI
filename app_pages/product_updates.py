from datetime import datetime

import pandas as pd
import streamlit as st

from config import BANK_ID, get_hindsight_client
from data_store import FeedbackStore
from intelligence_lab import parse_customer_ids
from ui import render_page_header


render_page_header(
    "Product update tracker",
    "Record releases and link each change to an affected feedback theme.",
    "Closed-loop intelligence",
)

with st.form("product_update", border=True):
    update = st.text_area(
        "Product change",
        placeholder="What did your team change or release?",
    )
    theme = st.text_input(
        "Affected feedback theme",
        placeholder="e.g. Checkout performance",
    )
    affected_customer_ids = st.text_input(
        "Affected customer IDs (optional)",
        placeholder="customer-1, customer-2",
        help=(
            "Enter IDs only when the customer association is explicitly known. "
            "Separate multiple IDs with commas."
        ),
    )
    release_date = st.date_input("Release date")
    submitted = st.form_submit_button(
        "Save product update",
        type="primary",
        icon=":material/save:",
        width="stretch",
    )

if submitted:
    if not update.strip():
        st.warning("Please describe the product update.")
    else:
        try:
            client = get_hindsight_client()
            try:
                client.retain(
                    bank_id=BANK_ID,
                    content=(
                        f"Product update: {update}\n"
                        f"Related feedback theme: {theme or 'Not specified'}\n"
                        f"Release date: {release_date}"
                    ),
                    context="Product change tracking",
                    metadata={"type": "product_update"},
                )
            finally:
                client.close()

            record = {
                "date": str(release_date),
                "update": update,
                "theme": theme or "Not specified",
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
            store = FeedbackStore()
            store.save_product_update(record)
            customer_ids = parse_customer_ids(affected_customer_ids)
            store.save_product_update_customer_ids(record, customer_ids)
            st.session_state.product_updates.insert(0, record)
            st.success("Product update saved locally and to Hindsight.")
        except Exception as error:
            st.error(f"Could not save product update: {error}")

st.subheader("Recorded product changes")
if st.session_state.product_updates:
    updates = pd.DataFrame(st.session_state.product_updates)
    st.dataframe(
        updates[["date", "update", "theme"]],
        column_config={
            "date": st.column_config.DateColumn("Release date"),
            "update": st.column_config.TextColumn("Description", width="large"),
            "theme": st.column_config.TextColumn("Affected theme"),
        },
        hide_index=True,
        alt="Recorded product updates and affected feedback themes",
    )
else:
    st.info("No product updates have been recorded yet.")

st.subheader("Customer associations")
if st.session_state.product_updates:
    association_options = {
        f'{update["date"]} · {update["update"][:60]}': update
        for update in st.session_state.product_updates
    }
    selected_label = st.selectbox(
        "Product update",
        list(association_options),
        key="product_update_association_select",
    )
    selected_update = association_options[selected_label]
    store = FeedbackStore()
    current_ids = store.load_product_update_customer_ids().get(
        str(selected_update["id"]),
        [],
    )

    with st.form("product_update_customer_associations", border=True):
        customer_ids = st.text_input(
            "Confirmed customer IDs",
            value=", ".join(current_ids),
            help=(
                "Enter only customer IDs explicitly known to be affected. "
                "Separate multiple IDs with commas."
            ),
        )
        save_associations = st.form_submit_button(
            "Save associations",
            type="primary",
            icon=":material/save:",
        )
        remove_associations = st.form_submit_button(
            "Remove all associations",
            icon=":material/delete:",
        )

    if save_associations:
        store.save_product_update_customer_ids(
            selected_update,
            parse_customer_ids(customer_ids),
        )
        st.success("Customer associations saved.")

    if remove_associations:
        store.delete_product_update_customer_ids(selected_update)
        st.success("All customer associations removed.")
else:
    st.caption("Save a product update to manage customer associations.")
