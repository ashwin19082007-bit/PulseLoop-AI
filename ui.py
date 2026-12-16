from typing import Any

import streamlit as st


def render_page_header(title: str, subtitle: str, eyebrow: str) -> None:
    st.title(title, icon=":material/insights:")
    st.caption(f"{eyebrow.upper()} · {subtitle}")


def render_metrics(metrics: dict[str, int]) -> None:
    with st.grid(4, row_height=150, gap="medium"):
        st.metric(
            "Total feedback",
            metrics["total"],
            border=True,
            height="stretch",
        )
        st.metric(
            "Positive",
            metrics["positive"],
            border=True,
            height="stretch",
        )
        st.metric(
            "Negative",
            metrics["negative"],
            border=True,
            height="stretch",
        )
        st.metric(
            "High urgency",
            metrics["high_urgency"],
            border=True,
            height="stretch",
        )


def render_data_source_note() -> None:
    st.caption(
        "Data source: records persisted by PulseLoop. No sample or synthetic "
        "feedback is added automatically."
    )


def build_feedback_record(
    feedback: str,
    source: str,
    customer_id: str,
    analysis: dict[str, Any],
    created_at: str,
) -> dict[str, Any]:
    return {
        "date": created_at,
        "source": source,
        "feedback": feedback,
        "customer_id": customer_id,
        "sentiment": analysis.get("sentiment", "Neutral"),
        "category": analysis.get("category", "Other"),
        "theme": analysis.get("theme", "General"),
        "summary": analysis.get("summary", ""),
        "urgency": analysis.get("urgency", "Medium"),
        "action": analysis.get("suggested_action", ""),
        "created_at": created_at,
    }
