
from analyzer import analyze_feedback
from memory import store_feedback, search_feedback, analyze_feedback_history


def process_feedback(feedback, source="manual", customer_id="anonymous"):
    """
    Complete feedback intelligence workflow:
    1. Analyze feedback with Groq.
    2. Retrieve relevant historical feedback.
    3. Store the new feedback in Hindsight.
    """

    if not feedback or not feedback.strip():
        raise ValueError("Please enter customer feedback.")

    # Step 1: Analyze new feedback
    analysis = analyze_feedback(feedback)

    # Step 2: Find relevant historical memories
    historical = search_feedback(
        f"Previous customer feedback about: {analysis['theme']}"
    )

    # Step 3: Store this feedback in persistent memory
    success, message = store_feedback(
        feedback=feedback,
        source=source,
        customer_id=customer_id
    )

    return {
        "analysis": analysis,
        "historical_feedback": historical,
        "memory_saved": success,
        "message": message
    }


def generate_feedback_insights(question):
    """Generate insights using accumulated Hindsight memories."""
    return analyze_feedback_history(question)
