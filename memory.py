
from config import get_hindsight_client, BANK_ID


def store_feedback(feedback, source="manual", customer_id="anonymous"):
    """Store customer feedback in Hindsight memory."""

    client = get_hindsight_client()

    try:
        content = (
            f"Customer ID: {customer_id}\n"
            f"Feedback source: {source}\n"
            f"Customer feedback: {feedback}"
        )

        client.retain(
            bank_id=BANK_ID,
            content=content,
            context="Customer product feedback",
            metadata={
                "source": source,
                "customer_id": customer_id,
                "type": "customer_feedback"
            }
        )

        return True, "Feedback successfully stored in Hindsight."

    finally:
        client.close()


def store_decision(decision, feedback_ids, product_update_ids):
    """Store a decision in Hindsight as supplementary memory."""

    client = get_hindsight_client()
    try:
        content = (
            f"Decision: {decision['title']}\n"
            f"Description: {decision['description']}\n"
            f"Rationale: {decision['rationale']}\n"
            f"Decision date: {decision['decision_date']}\n"
            f"Status: {decision['status']}\n"
            f"Outcome notes: {decision.get('outcome_notes', '')}\n"
            f"Supporting feedback IDs: {', '.join(map(str, feedback_ids)) or 'None'}\n"
            f"Supporting product update IDs: "
            f"{', '.join(map(str, product_update_ids)) or 'None'}"
        )
        client.retain(
            bank_id=BANK_ID,
            content=content,
            context="Product decision memory",
            metadata={
                "type": "product_decision",
                "decision_id": str(decision["id"]),
                "status": decision["status"],
            },
        )
        return True, "Decision synchronized to Hindsight."
    finally:
        client.close()


def search_feedback(query):
    """Retrieve relevant historical feedback."""

    client = get_hindsight_client()

    try:
        result = client.recall(
            bank_id=BANK_ID,
            query=query,
            budget="mid",
            include_chunks=True,
        )

        return [
            {
                "text": memory.text,
                "chunk_text": [
                    chunk.text
                    for chunk in (result.chunks or {}).values()
                    if chunk and chunk.text
                ],
                "type": memory.type,
                "metadata": memory.metadata or {},
                "document_id": memory.document_id,
                "occurred_start": memory.occurred_start,
                "occurred_end": memory.occurred_end,
            }
            for memory in result.results
        ]

    finally:
        client.close()


def analyze_feedback_history(query):
    """Reason over historical feedback using Hindsight."""

    client = get_hindsight_client()

    try:
        response = client.reflect(
            bank_id=BANK_ID,
            query=query,
            budget="mid"
        )

        return response.text

    finally:
        client.close()


def initialize_bank():
    client = get_hindsight_client()
    try:
        return client.create_bank(
            bank_id=BANK_ID,
            name="PulseLoop Customer Feedback",
            mission=(
                "Remember customer feedback, recurring issues, "
                "sentiment trends, and product changes."
            )
        )
    finally:
        client.close()
