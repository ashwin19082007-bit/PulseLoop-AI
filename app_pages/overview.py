from datetime import date

import pandas as pd
import streamlit as st

from analytics import (
    build_bar_chart,
    build_pie_chart,
    build_trend_chart,
    calculate_metrics,
    count_values,
    feedback_dataframe,
    feedback_trends,
)
from ui import render_data_source_note, render_metrics, render_page_header


render_page_header(
    "Feedback intelligence overview",
    "A live view of the feedback stored in PulseLoop.",
    "Analytics",
)
render_data_source_note()

records = st.session_state.feedback_history
dataframe = feedback_dataframe(records)

if dataframe.empty:
    st.info(
        "No feedback has been stored yet. Submit feedback or import a CSV to "
        "populate this dashboard."
    )
    st.stop()

minimum_date = dataframe["date"].min().date()
maximum_date = dataframe["date"].max().date()

with st.container(horizontal=True, vertical_alignment="center"):
    date_range = st.date_input(
        "Feedback date range",
        value=(minimum_date, maximum_date),
        min_value=minimum_date,
        max_value=maximum_date,
        key="overview_date_range",
    )
    source_options = ["All channels"] + sorted(
        dataframe["source"].dropna().astype(str).unique().tolist()
    )
    source = st.selectbox(
        "Feedback channel",
        source_options,
        key="overview_source",
    )

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date = end_date = date_range

filtered = dataframe[
    (dataframe["date"].dt.date >= start_date)
    & (dataframe["date"].dt.date <= end_date)
]
if source != "All channels":
    filtered = filtered[filtered["source"] == source]

if filtered.empty:
    st.warning("No stored feedback matches the selected filters.")
    st.stop()

render_metrics(calculate_metrics(filtered.to_dict("records")))

sentiment_counts = count_values(filtered, "sentiment")
channel_counts = count_values(filtered, "source")
theme_counts = count_values(filtered, "theme", limit=10)
trend_counts = feedback_trends(filtered)

left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.subheader("Sentiment distribution")
        st.echarts_chart(
            build_pie_chart(
                sentiment_counts,
                "Sentiment",
                "Sentiment distribution for the selected stored feedback",
            ),
            alt="Sentiment distribution for the selected stored feedback",
        )

with right:
    with st.container(border=True):
        st.subheader("Feedback channels")
        st.echarts_chart(
            build_bar_chart(
                channel_counts,
                "source",
                "Feedback by channel",
            ),
            alt="Feedback count by stored feedback channel",
        )

left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.subheader("Recurring themes")
        st.echarts_chart(
            build_bar_chart(
                theme_counts,
                "theme",
                "Most common themes",
                horizontal=True,
            ),
            alt="Most common themes in the selected stored feedback",
            height=420,
        )

with right:
    with st.container(border=True):
        st.subheader("Feedback trend")
        st.echarts_chart(
            build_trend_chart(trend_counts, "Feedback volume over time"),
            alt="Daily feedback volume from stored records",
        )

st.subheader("Recent feedback")
display_columns = [
    "date",
    "source",
    "customer_id",
    "sentiment",
    "category",
    "theme",
    "urgency",
    "summary",
]
st.dataframe(
    filtered[display_columns].sort_values("date", ascending=False),
    column_config={
        "date": st.column_config.DatetimeColumn("Date", format="MMM DD, YYYY HH:mm"),
        "customer_id": st.column_config.TextColumn("Customer"),
        "summary": st.column_config.TextColumn("Summary", width="large"),
    },
    hide_index=True,
    alt="Recent stored customer feedback",
)

export_dataframe = filtered.sort_values("date", ascending=False)
st.download_button(
    "Export filtered feedback",
    data=export_dataframe.to_csv(index=False).encode("utf-8"),
    file_name="pulseloop-feedback.csv",
    mime="text/csv",
    icon=":material/download:",
    width="stretch",
)
