import re
from collections import Counter
from typing import Any

from intelligence_lab import issue_dna


PRIORITIES = {"High", "Medium", "Low"}
EFFORT_VALUES = {"Low", "Medium", "High"}
CONFIDENCE_VALUES = {"Low", "Medium", "High"}

RECOMMENDATION_FIELDS = {
    "feature_or_improvement",
    "problem_addressed",
    "supporting_feedback_ids",
    "evidence_summary",
    "priority",
    "implementation_effort",
    "expected_customer_impact",
    "suggested_timeframe",
    "ai_confidence",
}


def _normalize_text(value: Any) -> str:
    normalized = re.sub(r"[^a-z0-9\s]", " ", str(value).casefold())
    return " ".join(normalized.split())


def has_sufficient_roadmap_evidence(records: list[dict[str, Any]]) -> bool:
    if len(records) < 2:
        return False

    distinct_feedback = {
        _normalize_text(record.get("feedback") or record.get("summary", ""))
        for record in records
    }
    distinct_feedback.discard("")
    return len(distinct_feedback) >= 2


def build_observed_facts(
    records: list[dict[str, Any]],
    product_updates: list[dict[str, Any]],
) -> dict[str, Any]:
    issue_groups = issue_dna(records)
    themes = Counter(
        str(record.get("theme", "Unknown")).strip() or "Unknown"
        for record in records
    )
    sentiments = Counter(
        str(record.get("sentiment", "Unknown")).strip() or "Unknown"
        for record in records
    )
    urgencies = Counter(
        str(record.get("urgency", "Unknown")).strip() or "Unknown"
        for record in records
    )

    return {
        "feedback_record_count": len(records),
        "affected_customer_count": len(
            {
                str(record["customer_id"]).strip()
                for record in records
                if record.get("customer_id")
                and str(record["customer_id"]).strip()
            }
        ),
        "theme_counts": dict(sorted(themes.items())),
        "sentiment_counts": dict(sorted(sentiments.items())),
        "urgency_counts": dict(sorted(urgencies.items())),
        "issue_groups": [
            {
                "issue": issue["issue"],
                "feedback_count": issue["record_count"],
                "affected_customer_count": issue["customer_count"],
                "feedback_ids": [
                    record["id"] for record in issue["records"]
                ],
            }
            for issue in issue_groups
        ],
        "product_update_count": len(product_updates),
        "product_updates": [
            {
                "id": update.get("id"),
                "date": update.get("date"),
                "theme": update.get("theme"),
                "update": update.get("update"),
            }
            for update in product_updates
        ],
        "resolution_status": "Not available in the existing feedback schema",
    }


def _validate_non_empty_string(value: Any, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string.")


def _evidence_matches_records(
    evidence_summary: str,
    supporting_records: list[dict[str, Any]],
) -> bool:
    evidence = _normalize_text(evidence_summary)
    if not evidence:
        return False

    evidence_tokens = set(evidence.split())
    for record in supporting_records:
        source = _normalize_text(
            f'{record.get("feedback", "")} {record.get("summary", "")}'
        )
        if evidence in source or source in evidence:
            return True

        source_tokens = set(source.split())
        shared_tokens = evidence_tokens & source_tokens
        if len(shared_tokens) >= 2:
            return True

    return False


def validate_roadmap_response(
    response: Any,
    feedback_records: list[dict[str, Any]],
) -> dict[str, Any]:
    if not isinstance(response, dict):
        raise ValueError("Roadmap analysis must be a JSON object.")
    if set(response) != {"recommendations"}:
        raise ValueError("Roadmap analysis must contain only recommendations.")

    recommendations = response["recommendations"]
    if not isinstance(recommendations, list) or not recommendations:
        raise ValueError("recommendations must be a non-empty list.")

    record_by_id = {
        int(record["id"]): record
        for record in feedback_records
        if record.get("id") is not None
    }
    validated = []

    for index, recommendation in enumerate(recommendations):
        if not isinstance(recommendation, dict):
            raise ValueError(f"Recommendation {index + 1} must be an object.")
        if set(recommendation) != RECOMMENDATION_FIELDS:
            raise ValueError(
                f"Recommendation {index + 1} has missing or unexpected fields."
            )

        for field in (
            "feature_or_improvement",
            "problem_addressed",
            "evidence_summary",
            "expected_customer_impact",
            "suggested_timeframe",
        ):
            _validate_non_empty_string(recommendation[field], field)

        if recommendation["priority"] not in PRIORITIES:
            raise ValueError(
                f"Recommendation {index + 1} has an invalid priority."
            )
        if recommendation["implementation_effort"] not in EFFORT_VALUES:
            raise ValueError(
                f"Recommendation {index + 1} has an invalid implementation effort."
            )
        if recommendation["ai_confidence"] not in CONFIDENCE_VALUES:
            raise ValueError(
                f"Recommendation {index + 1} has an invalid AI confidence."
            )

        feedback_ids = recommendation["supporting_feedback_ids"]
        if not isinstance(feedback_ids, list) or not feedback_ids:
            raise ValueError(
                f"Recommendation {index + 1} must cite supporting feedback IDs."
            )

        supporting_ids = []
        for feedback_id in feedback_ids:
            if isinstance(feedback_id, bool) or not isinstance(feedback_id, int):
                raise ValueError("Supporting feedback IDs must be integers.")
            if feedback_id not in record_by_id:
                raise ValueError(
                    f"Supporting feedback ID {feedback_id} does not exist."
                )
            supporting_ids.append(feedback_id)

        if len(set(supporting_ids)) != len(supporting_ids):
            raise ValueError("Supporting feedback IDs must not contain duplicates.")

        supporting_records = [
            record_by_id[feedback_id] for feedback_id in supporting_ids
        ]
        if not _evidence_matches_records(
            recommendation["evidence_summary"],
            supporting_records,
        ):
            raise ValueError(
                f"Recommendation {index + 1} evidence does not match "
                "the supporting feedback records."
            )

        validated.append(
            {
                **recommendation,
                "supporting_feedback_ids": supporting_ids,
                "supporting_records": supporting_records,
            }
        )

    return {"recommendations": validated}
