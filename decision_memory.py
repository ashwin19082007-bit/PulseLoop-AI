from datetime import date, datetime
from typing import Any


DECISION_STATUSES = {
    "Proposed",
    "Approved",
    "In Progress",
    "Completed",
    "Reversed",
    "Deferred",
}


def validate_decision_input(
    decision: dict[str, Any],
    feedback_ids: list[int],
    product_update_ids: list[int],
) -> dict[str, Any]:
    for field in ("title", "description", "rationale"):
        value = decision.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string.")

    decision_date = decision.get("decision_date")
    if not isinstance(decision_date, str):
        raise ValueError("decision_date must be an ISO-formatted string.")
    try:
        parsed_date = date.fromisoformat(decision_date)
    except ValueError as error:
        raise ValueError("decision_date must be a valid ISO date.") from error
    if parsed_date.isoformat() != decision_date:
        raise ValueError("decision_date must use YYYY-MM-DD format.")

    status = decision.get("status")
    if status not in DECISION_STATUSES:
        raise ValueError("Decision status is invalid.")

    outcome_notes = decision.get("outcome_notes", "")
    if not isinstance(outcome_notes, str):
        raise ValueError("outcome_notes must be a string.")

    normalized_feedback_ids = _normalize_ids(feedback_ids, "feedback")
    normalized_update_ids = _normalize_ids(
        product_update_ids,
        "product update",
    )

    now = datetime.now().isoformat(timespec="seconds")
    return {
        "title": decision["title"].strip(),
        "description": decision["description"].strip(),
        "rationale": decision["rationale"].strip(),
        "decision_date": decision_date,
        "status": status,
        "outcome_notes": outcome_notes.strip(),
        "created_at": decision.get("created_at", now),
        "updated_at": now,
    }, normalized_feedback_ids, normalized_update_ids


def _normalize_ids(ids: list[int], label: str) -> list[int]:
    normalized = []
    for value in ids:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{label} IDs must be integers.")
        normalized.append(value)
    if len(set(normalized)) != len(normalized):
        raise ValueError(f"Duplicate {label} IDs are not allowed.")
    return sorted(normalized)
