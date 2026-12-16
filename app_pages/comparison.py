import pandas as pd
import streamlit as st

from analytics import comparison_metrics, feedback_dataframe
from ui import render_page_header


render_page_header(
    "Before-and-after comparison",
    "Compare stored feedback around a release without attributing causality.",
    "Release analysis",
)

if not st.session_state.product_updates:
    st.info("Record a product update before running a comparison.")
    st.stop()

updates = st.session_state.product_updates
selected_index = st.selectbox(
    "Product update",
    range(len(updates)),
    format_func=lambda index: (
        f'{updates[index]["date"]} · {updates[index]["update"][:60]}'
    ),
    key="comparison_update",
)
selected_update = updates[selected_index]

feedback = feedback_dataframe(st.session_state.feedback_history)
if feedback.empty:
    st.info("No feedback has been stored yet.")
    st.stop()

theme_options = ["All themes"] + sorted(
    feedback["theme"].dropna().astype(str).unique().tolist()
)
default_theme = selected_update.get("theme", "Not specified")
default_index = (
    theme_options.index(default_theme) if default_theme in theme_options else 0
)
theme = st.selectbox(
    "Feedback theme",
    theme_options,
    index=default_index,
    key="comparison_theme",
)
window_days = st.selectbox(
    "Comparison window",
    [30, 60, 90],
    index=1,
    format_func=lambda days: f"{days} days before and after",
    key="comparison_window",
)

update_date = pd.to_datetime(selected_update["date"]).date()
before, after = comparison_metrics(
    feedback,
    update_date,
    window_days,
    theme=None if theme == "All themes" else theme,
)

st.warning(
    "This is a descriptive comparison of stored feedback only. "
    "It does not prove that the product update caused any change.",
    icon=":material/info:",
)

before_column, after_column = st.columns(2)
with before_column:
    st.subheader(f"Before · {window_days} days")
    st.metric("Feedback", before["total"])
    st.metric("Positive", before["positive"])
    st.metric("Negative", before["negative"])
    st.metric("High urgency", before["high_urgency"])

with after_column:
    st.subheader(f"After · {window_days} days")
    st.metric("Feedback", after["total"])
    st.metric("Positive", after["positive"])
    st.metric("Negative", after["negative"])
    st.metric("High urgency", after["high_urgency"])

comparison = pd.DataFrame(
    [
        {"period": "Before", **before},
        {"period": "After", **after},
    ]
)
st.subheader("Metric comparison")
st.echarts_chart(
    {
        "tooltip": {"trigger": "axis"},
        "legend": {},
        "dataset": {"source": comparison},
        "xAxis": {"type": "category"},
        "yAxis": {"type": "value", "minInterval": 1},
        "series": [
            {"type": "bar", "encode": {"x": "period", "y": "total"}},
            {"type": "bar", "encode": {"x": "period", "y": "positive"}},
            {"type": "bar", "encode": {"x": "period", "y": "negative"}},
            {"type": "bar", "encode": {"x": "period", "y": "high_urgency"}},
        ],
    },
    alt="Before-and-after feedback totals, positive, negative, and high urgency",
)
