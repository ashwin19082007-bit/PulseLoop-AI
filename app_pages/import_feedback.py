from datetime import datetime

import pandas as pd
import streamlit as st

from agent import process_feedback
from data_store import FeedbackStore
from ui import build_feedback_record, render_page_header


render_page_header(
    "Import feedback",
    "Analyze a CSV and retain every valid row in PulseLoop and Hindsight.",
    "Multi-channel import",
)

uploaded = st.file_uploader(
    "Upload customer feedback CSV",
    type=["csv"],
    help="The CSV must contain a feedback column.",
)

if uploaded:
    try:
        dataframe = pd.read_csv(uploaded)
        st.subheader("Preview")
        st.dataframe(
            dataframe.head(10),
            hide_index=True,
            alt="Preview of uploaded customer feedback",
        )

        if "feedback" not in dataframe.columns:
            st.error("Your CSV needs a column named 'feedback'.")
        elif st.button(
            "Analyze and import all feedback",
            type="primary",
            icon=":material/upload:",
        ):
            progress = st.progress(0)
            completed = 0

            for index, row in dataframe.iterrows():
                feedback = str(row["feedback"])
                if not feedback.strip() or feedback.lower() == "nan":
                    progress.progress((index + 1) / len(dataframe))
                    continue

                source = str(row.get("source", "CSV"))
                if source.lower() == "nan":
                    source = "CSV"
                customer_id = str(row.get("customer_id", "anonymous"))
                if customer_id.lower() == "nan":
                    customer_id = "anonymous"

                try:
                    result = process_feedback(feedback, source, customer_id)
                    created_at = datetime.now().isoformat(timespec="seconds")
                    record = build_feedback_record(
                        feedback,
                        source,
                        customer_id,
                        result["analysis"],
                        created_at,
                    )
                    FeedbackStore().save_feedback(record)
                    st.session_state.feedback_history.append(record)
                    completed += 1
                except Exception as error:
                    st.warning(f"Row {index + 1} failed: {error}")

                progress.progress((index + 1) / len(dataframe))

            st.success(
                f"Imported {completed} of {len(dataframe)} feedback entries."
            )
    except Exception as error:
        st.error(f"CSV import failed: {error}")
