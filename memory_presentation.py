import re
from difflib import SequenceMatcher
from typing import Any


THEME_RULES = (
    (
        "Checkout Speed",
        (
            "checkout",
            "cart",
            "payment page",
            "slow checkout",
            "checkout speed",
        ),
    ),
    (
        "Payment Reliability",
        (
            "payment",
            "transaction",
            "card",
            "charged",
            "declined",
            "payment failed",
        ),
    ),
    (
        "Mobile App Stability",
        (
            "mobile",
            "app crash",
            "crashes",
            "freeze",
            "frozen",
            "android",
            "ios",
            "iphone",
        ),
    ),
)


def _normalize_text(text: str) -> str:
    normalized = text.casefold()
    normalized = re.sub(r"[^a-z0-9\s]", " ", normalized)
    return " ".join(normalized.split())


def _is_near_duplicate(left: str, right: str) -> bool:
    if left == right:
        return True
    if len(left) < 30 or len(right) < 30:
        return False
    return SequenceMatcher(None, left, right).ratio() >= 0.88


def _extract_customer_id(item: dict[str, Any]) -> str | None:
    metadata = item.get("metadata") or {}
    customer_id = metadata.get("customer_id")
    if customer_id:
        return str(customer_id)

    match = re.search(
        r"customer\s*(?:id)?\s*[:=]\s*([^\s,\n]+)",
        item.get("text", ""),
        flags=re.IGNORECASE,
    )
    return match.group(1) if match else None


def _matching_customer_ids(
    item: dict[str, Any],
    stored_records: list[dict[str, Any]],
) -> set[str]:
    customer_ids = set()
    customer_id = _extract_customer_id(item)
    if customer_id:
        customer_ids.add(customer_id)

    recalled_text = _normalize_text(item.get("text", ""))
    for record in stored_records:
        stored_text = _normalize_text(record.get("feedback", ""))
        if (
            stored_text
            and (
                recalled_text == stored_text
                or (
                    len(stored_text) >= 30
                    and len(recalled_text) >= 30
                    and SequenceMatcher(None, recalled_text, stored_text).ratio()
                    >= 0.88
                )
            )
            and record.get("customer_id")
        ):
            customer_ids.add(str(record["customer_id"]))

    return customer_ids


def classify_theme(text: str) -> str:
    normalized = _normalize_text(text)
    for theme, keywords in THEME_RULES:
        if any(keyword in normalized for keyword in keywords):
            return theme
    return "Other / Unrelated"


def deduplicate_recall_results(
    recall_results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    unique_results = []
    normalized_texts = []

    for item in recall_results:
        normalized = _normalize_text(str(item.get("text", "")))
        if not normalized:
            continue
        if any(
            _is_near_duplicate(normalized, existing)
            for existing in normalized_texts
        ):
            continue

        normalized_texts.append(normalized)
        unique_results.append(item)

    return unique_results


def group_recall_by_theme(
    recall_results: list[dict[str, Any]],
    stored_records: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    stored_records = stored_records or []
    grouped: dict[str, list[dict[str, Any]]] = {}
    for item in deduplicate_recall_results(recall_results):
        theme = classify_theme(item.get("text", ""))
        grouped.setdefault(theme, []).append(item)

    themes = []
    for theme, items in grouped.items():
        customer_ids = set()
        for item in items:
            customer_ids.update(_matching_customer_ids(item, stored_records))
        record_count = len(items)
        themes.append(
            {
                "theme": theme,
                "records": items,
                "record_count": record_count,
                "customer_count": len(customer_ids),
                "recurring": record_count >= 2 or len(customer_ids) >= 2,
            }
        )

    themes.sort(
        key=lambda item: (
            not item["recurring"],
            item["theme"] == "Other / Unrelated",
            -item["record_count"],
            item["theme"],
        )
    )
    return themes
