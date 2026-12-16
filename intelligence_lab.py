import re
from collections import defaultdict
from datetime import datetime
from difflib import SequenceMatcher
from typing import Any


def _normalize_text(text: str) -> str:
    normalized = re.sub(r"[^a-z0-9\s]", " ", text.casefold())
    return " ".join(normalized.split())


def _text_similarity(left: str, right: str) -> float:
    left_tokens = set(_normalize_text(left).split())
    right_tokens = set(_normalize_text(right).split())
    if not left_tokens or not right_tokens:
        return 0.0

    overlap = len(left_tokens & right_tokens) / len(left_tokens | right_tokens)
    sequence = SequenceMatcher(
        None,
        _normalize_text(left),
        _normalize_text(right),
    ).ratio()
    return max(overlap, sequence)


def _parse_date(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def issue_dna(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group related feedback into issue clusters without changing source records."""

    clusters: list[list[dict[str, Any]]] = []
    for record in records:
        feedback = str(record.get("feedback", ""))
        theme = str(record.get("theme", "Other"))
        matching_index = None

        for index, cluster in enumerate(clusters):
            representative = cluster[0]
            same_theme = (
                str(representative.get("theme", "Other")).casefold()
                == theme.casefold()
                and theme.casefold() not in {"other", "general"}
            )
            similarity = _text_similarity(
                feedback,
                str(representative.get("feedback", "")),
            )
            if same_theme or similarity >= 0.48:
                matching_index = index
                break

        if matching_index is None:
            clusters.append([record])
        else:
            clusters[matching_index].append(record)

    results = []
    for cluster in clusters:
        themes = [str(record.get("theme", "Other")) for record in cluster]
        issue_name = max(set(themes), key=themes.count)
        customer_ids = {
            str(record["customer_id"])
            for record in cluster
            if record.get("customer_id")
        }
        results.append(
            {
                "issue": issue_name,
                "records": cluster,
                "record_count": len(cluster),
                "customer_count": len(customer_ids),
            }
        )

    return sorted(
        results,
        key=lambda item: (-item["record_count"], item["issue"].casefold()),
    )


def churn_risk_radar(
    records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Calculate explainable customer risk signals, not churn predictions."""

    by_customer: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        customer_id = str(record.get("customer_id", "anonymous")).strip()
        if customer_id:
            by_customer[customer_id].append(record)

    risks = []
    for customer_id, customer_records in by_customer.items():
        negative_count = sum(
            str(record.get("sentiment", "")).casefold() == "negative"
            for record in customer_records
        )
        high_urgency_count = sum(
            str(record.get("urgency", "")).casefold() == "high"
            for record in customer_records
        )
        risk_records = sum(
            str(record.get("sentiment", "")).casefold() == "negative"
            or str(record.get("urgency", "")).casefold() == "high"
            for record in customer_records
        )

        if risk_records < 2:
            continue

        dates = [
            parsed
            for record in customer_records
            if (parsed := _parse_date(record.get("date")))
        ]
        latest_date = max(dates) if dates else None
        score = min(
            100,
            30 * negative_count + 35 * high_urgency_count
            + 10 * max(0, len(customer_records) - 2),
        )
        risks.append(
            {
                "customer_id": customer_id,
                "risk_score": score,
                "record_count": len(customer_records),
                "negative_count": negative_count,
                "high_urgency_count": high_urgency_count,
                "latest_feedback_date": latest_date,
                "signal": (
                    "High risk signal"
                    if score >= 65
                    else "Moderate risk signal"
                ),
            }
        )

    return sorted(
        risks,
        key=lambda item: (
            -item["risk_score"],
            item["customer_id"].casefold(),
        ),
    )


def fix_priority_engine(
    records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Rank issue clusters using frequency, urgency, persistence, and impact."""

    priorities = []
    for issue in issue_dna(records):
        issue_records = issue["records"]
        frequency = issue["record_count"]
        high_urgency_count = sum(
            str(record.get("urgency", "")).casefold() == "high"
            for record in issue_records
        )
        dates = [
            parsed
            for record in issue_records
            if (parsed := _parse_date(record.get("date")))
        ]
        persistence_days = (
            (max(dates) - min(dates)).days if len(dates) >= 2 else 0
        )
        frequency_score = min(100, frequency * 15)
        urgency_score = min(100, high_urgency_count * 30)
        persistence_score = min(100, persistence_days * 5)
        impact_score = min(100, issue["customer_count"] * 20)
        score = round(
            frequency_score * 0.30
            + urgency_score * 0.30
            + persistence_score * 0.20
            + impact_score * 0.20
        )
        priorities.append(
            {
                **issue,
                "frequency_score": frequency_score,
                "urgency_score": urgency_score,
                "persistence_score": persistence_score,
                "impact_score": impact_score,
                "priority_score": score,
            }
        )

    return sorted(
        priorities,
        key=lambda item: (-item["priority_score"], item["issue"].casefold()),
    )


def customer_timeline(
    records: list[dict[str, Any]],
    updates: list[dict[str, Any]],
    customer_id: str,
    customer_associations: dict[str, list[str]] | None = None,
) -> dict[str, Any]:
    normalized_customer_id = str(customer_id).strip()
    customer_records = sorted(
        [
            record
            for record in records
            if record.get("customer_id")
            and str(record["customer_id"]).strip() == normalized_customer_id
        ],
        key=lambda record: _parse_date(record.get("date"))
        or datetime.min,
    )

    customer_specific_updates = []
    related_updates = []
    customer_themes = {
        str(record.get("theme", "")).casefold()
        for record in customer_records
    }
    customer_associations = customer_associations or {}
    for update in updates:
        update_theme = str(update.get("theme", "")).casefold()
        associated_customer_ids = {
            str(associated_id).strip()
            for associated_id in customer_associations.get(
                str(update.get("id", "")),
                [],
            )
        }
        if normalized_customer_id in associated_customer_ids:
            customer_specific_updates.append(update)
        elif update_theme in customer_themes:
            related_updates.append(update)

    return {
        "customer_id": normalized_customer_id,
        "feedback": customer_records,
        "customer_specific_updates": sorted(
            customer_specific_updates,
            key=lambda update: str(update.get("date", "")),
        ),
        "related_updates": sorted(
            related_updates,
            key=lambda update: str(update.get("date", "")),
        ),
        "product_updates": sorted(
            customer_specific_updates + related_updates,
            key=lambda update: str(update.get("date", "")),
        ),
    }


def build_customer_timeline_rows(
    timeline: dict[str, Any],
) -> list[dict[str, Any]]:
    rows = [
        {
            "Date": record.get("date") or "Date unavailable",
            "Type": "Feedback",
            "Summary": record.get("summary") or record["feedback"],
            "Sentiment": record.get("sentiment"),
            "Urgency": record.get("urgency"),
            "Theme": record.get("theme"),
        }
        for record in timeline["feedback"]
    ]
    rows.extend(
        {
            "Date": update.get("date") or "Date unavailable",
            "Type": "Customer-specific product update",
            "Summary": update["update"],
            "Sentiment": "",
            "Urgency": "",
            "Theme": update.get("theme"),
            "Relationship": "Explicitly associated",
        }
        for update in timeline.get("customer_specific_updates", [])
    )
    rows.extend(
        {
            "Date": update.get("date") or "Date unavailable",
            "Type": "Related product update",
            "Summary": update["update"],
            "Sentiment": "",
            "Urgency": "",
            "Theme": update.get("theme"),
            "Relationship": "Theme-matched only",
        }
        for update in timeline.get("related_updates", [])
    )
    return sorted(
        rows,
        key=lambda row: (
            _parse_date(row["Date"]) is None,
            _parse_date(row["Date"]) or datetime.min,
        ),
    )


def feedback_without_customer_id(
    records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    return [
        record
        for record in records
        if not record.get("customer_id")
        or not str(record["customer_id"]).strip()
    ]


def parse_customer_ids(raw_customer_ids: str) -> list[str]:
    return sorted(
        {
            customer_id.strip()
            for customer_id in raw_customer_ids.split(",")
            if customer_id.strip()
        },
        key=str.casefold,
    )


def calculate_what_if(
    issue_records: list[dict[str, Any]],
    reduction_percent: float,
) -> dict[str, Any]:
    """Return hypothetical estimates; not observed or actual outcomes."""

    reduction = min(100.0, max(0.0, reduction_percent)) / 100
    negative_records = [
        record
        for record in issue_records
        if str(record.get("sentiment", "")).casefold() == "negative"
    ]
    affected_customers = {
        str(record["customer_id"])
        for record in negative_records
        if record.get("customer_id")
    }
    high_urgency_count = sum(
        str(record.get("urgency", "")).casefold() == "high"
        for record in negative_records
    )
    estimated_feedback_reduction = len(negative_records) * reduction
    estimated_customer_reduction = len(affected_customers) * reduction
    estimated_high_urgency_reduction = high_urgency_count * reduction

    return {
        "current_feedback_records": len(negative_records),
        "current_affected_customers": len(affected_customers),
        "current_high_urgency_records": high_urgency_count,
        "reduction_percent": reduction_percent,
        "estimated_feedback_reduction": round(estimated_feedback_reduction, 1),
        "estimated_customer_reduction": round(estimated_customer_reduction, 1),
        "estimated_high_urgency_reduction": round(
            estimated_high_urgency_reduction,
            1,
        ),
        "estimated_remaining_feedback": round(
            len(negative_records) * (1 - reduction),
            1,
        ),
    }
