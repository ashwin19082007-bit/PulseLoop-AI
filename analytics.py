from collections import Counter
from datetime import date, timedelta
from typing import Any

import pandas as pd


def feedback_dataframe(records: list[dict[str, Any]]) -> pd.DataFrame:
    columns = [
        "date",
        "source",
        "feedback",
        "customer_id",
        "sentiment",
        "category",
        "theme",
        "summary",
        "urgency",
        "action",
        "created_at",
    ]
    if not records:
        return pd.DataFrame(columns=columns)

    dataframe = pd.DataFrame(records)
    dataframe["date"] = pd.to_datetime(dataframe["date"], errors="coerce")
    return dataframe


def calculate_metrics(records: list[dict[str, Any]]) -> dict[str, int]:
    sentiments = Counter(
        str(record.get("sentiment", "Neutral")).lower() for record in records
    )
    urgencies = Counter(
        str(record.get("urgency", "Medium")).lower() for record in records
    )
    return {
        "total": len(records),
        "positive": sentiments["positive"],
        "negative": sentiments["negative"],
        "high_urgency": urgencies["high"],
    }


def count_values(
    dataframe: pd.DataFrame, column: str, limit: int | None = None
) -> pd.DataFrame:
    if dataframe.empty:
        return pd.DataFrame(columns=[column, "count"])

    counts = (
        dataframe[column]
        .fillna("Unknown")
        .astype(str)
        .str.strip()
        .replace("", "Unknown")
        .value_counts()
        .rename_axis(column)
        .reset_index(name="count")
    )
    if limit is not None:
        counts = counts.head(limit)
    return counts


def feedback_trends(dataframe: pd.DataFrame) -> pd.DataFrame:
    if dataframe.empty:
        return pd.DataFrame(columns=["date", "feedback_count"])

    trends = (
        dataframe.dropna(subset=["date"])
        .assign(date=lambda frame: frame["date"].dt.floor("D"))
        .groupby("date", as_index=False)
        .size()
        .rename(columns={"size": "feedback_count"})
        .sort_values("date")
    )
    return trends


def build_pie_chart(dataframe: pd.DataFrame, title: str, alt: str) -> dict[str, Any]:
    return {
        "title": {"text": title, "left": "center"},
        "tooltip": {"trigger": "item"},
        "legend": {"orient": "vertical", "left": "left"},
        "dataset": {"source": dataframe},
        "series": [
            {
                "type": "pie",
                "radius": ["38%", "68%"],
                "avoidLabelOverlap": True,
                "encode": {"itemName": dataframe.columns[0], "value": "count"},
            }
        ],
    }


def build_bar_chart(
    dataframe: pd.DataFrame,
    category_column: str,
    title: str,
    *,
    horizontal: bool = False,
) -> dict[str, Any]:
    option: dict[str, Any] = {
        "title": {"text": title, "left": "center"},
        "tooltip": {"trigger": "axis"},
        "dataset": {"source": dataframe},
        "series": [{"type": "bar", "encode": {"x": category_column, "y": "count"}}],
    }
    if horizontal:
        option["xAxis"] = {"type": "value"}
        option["yAxis"] = {"type": "category"}
        option["series"][0]["encode"] = {"x": "count", "y": category_column}
    else:
        option["xAxis"] = {"type": "category", "axisLabel": {"rotate": 25}}
        option["yAxis"] = {"type": "value"}
    return option


def build_trend_chart(dataframe: pd.DataFrame, title: str) -> dict[str, Any]:
    return {
        "title": {"text": title, "left": "center"},
        "tooltip": {"trigger": "axis"},
        "dataset": {"source": dataframe},
        "xAxis": {"type": "time"},
        "yAxis": {"type": "value", "minInterval": 1},
        "series": [
            {
                "type": "line",
                "smooth": True,
                "showSymbol": True,
                "encode": {"x": "date", "y": "feedback_count"},
            }
        ],
    }


def comparison_metrics(
    dataframe: pd.DataFrame,
    update_date: date,
    window_days: int,
    theme: str | None = None,
) -> tuple[dict[str, int], dict[str, int]]:
    if dataframe.empty:
        empty = {"total": 0, "positive": 0, "negative": 0, "high_urgency": 0}
        return empty, empty.copy()

    filtered = dataframe.copy()
    if theme:
        filtered = filtered[
            filtered["theme"].fillna("").astype(str).str.casefold()
            == theme.casefold()
        ]

    start = pd.Timestamp(update_date - timedelta(days=window_days))
    end = pd.Timestamp(update_date)
    after_start = pd.Timestamp(update_date)
    after_end = pd.Timestamp(update_date + timedelta(days=window_days))

    before = filtered[(filtered["date"] >= start) & (filtered["date"] < end)]
    after = filtered[(filtered["date"] >= after_start) & (filtered["date"] < after_end)]
    return (
        calculate_metrics(before.to_dict("records")),
        calculate_metrics(after.to_dict("records")),
    )
