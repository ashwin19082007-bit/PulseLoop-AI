import re
from typing import Any


REQUIRED_FIELDS = {
    "issue",
    "possible_root_cause",
    "supporting_feedback_ids",
    "supporting_evidence",
    "confidence",
    "evidence_gaps",
    "recommended_investigation",
}
CONFIDENCE_VALUES = {"Low", "Medium", "High"}


def _normalize_text(value: Any) -> str:
    normalized = re.sub(r"[^a-z0-9\s]", " ", str(value).casefold())
    return " ".join(normalized.split())


def has_sufficient_evidence(records: list[dict[str, Any]]) -> bool:
    if len(records) < 2:
        return False

    distinct_text = {
        _normalize_text(record.get("feedback") or record.get("summary", ""))
        for record in records
    }
    distinct_text.discard("")
    return len(distinct_text) >= 2


def validate_root_cause_response(
    response: Any,
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    if not isinstance(response, dict):
        raise ValueError("Root-cause analysis must be a JSON object.")

    missing_fields = REQUIRED_FIELDS - set(response)
    if missing_fields:
        raise ValueError(
            "Root-cause analysis is missing required fields: "
            + ", ".join(sorted(missing_fields))
        )

    if set(response) != REQUIRED_FIELDS:
        raise ValueError("Root-cause analysis contains unexpected fields.")

    if not isinstance(response["issue"], str) or not response["issue"].strip():
        raise ValueError("Root-cause issue must be a non-empty string.")
    if (
        not isinstance(response["possible_root_cause"], str)
        or not response["possible_root_cause"].strip()
    ):
        raise ValueError("Possible root cause must be a non-empty string.")
    if response["confidence"] not in CONFIDENCE_VALUES:
        raise ValueError("Root-cause confidence is invalid.")

    for field in (
        "supporting_evidence",
        "evidence_gaps",
        "recommended_investigation",
    ):
        if not isinstance(response[field], list) or not response[field]:
            raise ValueError(f"{field} must be a non-empty list.")
        if any(not isinstance(item, str) or not item.strip() for item in response[field]):
            raise ValueError(f"{field} must contain non-empty strings.")

    if (
        not isinstance(response["supporting_feedback_ids"], list)
        or not response["supporting_feedback_ids"]
    ):
        raise ValueError("supporting_feedback_ids must be a non-empty list.")

    record_by_id = {
        int(record["id"]): record
        for record in records
        if record.get("id") is not None
    }
    supporting_ids = []
    for feedback_id in response["supporting_feedback_ids"]:
        if isinstance(feedback_id, bool) or not isinstance(feedback_id, int):
            raise ValueError("Supporting feedback IDs must be integers.")
        if feedback_id not in record_by_id:
            raise ValueError(
                f"Supporting feedback ID {feedback_id} is not in the selected records."
            )
        supporting_ids.append(feedback_id)

    if len(set(supporting_ids)) != len(supporting_ids):
        raise ValueError("Supporting feedback IDs must not contain duplicates.")

    evidence_text = [
        _normalize_text(item)
        for item in response["supporting_evidence"]
    ]
    supported_records = [record_by_id[feedback_id] for feedback_id in supporting_ids]
    record_text = [
        _normalize_text(
            f'{record.get("feedback", "")} {record.get("summary", "")}'
        )
        for record in supported_records
    ]

    for evidence in evidence_text:
        if not evidence or not any(
            evidence in source_text or source_text in evidence
            for source_text in record_text
        ):
            raise ValueError(
                "Supporting evidence does not match the referenced feedback records."
            )

    return {
        **response,
        "supporting_feedback_ids": supporting_ids,
        "supporting_records": supported_records,
    }
