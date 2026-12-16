
import json
from config import get_groq_client


def analyze_feedback(feedback):
    """Analyze customer feedback using Groq AI."""

    client = get_groq_client()

    prompt = f"""
You are PulseLoop AI, a customer feedback intelligence agent.

Analyze this customer feedback:

{feedback}

Return ONLY valid JSON with these fields:
{{
    "sentiment": "Positive, Negative, or Neutral",
    "category": "Bug, Feature Request, UX, Performance, Pricing, or Other",
    "theme": "Short description of the main issue or idea",
    "summary": "One sentence summary",
    "urgency": "High, Medium, or Low",
    "suggested_action": "A practical next step for the product team"
}}
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": "You analyze customer feedback accurately. Return valid JSON only."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2
    )

    result = response.choices[0].message.content

    try:
        return json.loads(result)
    except (json.JSONDecodeError, TypeError):
        raise ValueError(
            "The AI returned an invalid response. Please try again."
        )


def analyze_root_cause(issue, feedback_records, hindsight_context=None):
    """Generate a structured, evidence-grounded root-cause hypothesis."""

    client = get_groq_client()
    evidence_records = [
        {
            "id": record["id"],
            "feedback": record.get("feedback", ""),
            "summary": record.get("summary", ""),
            "theme": record.get("theme", ""),
            "category": record.get("category", ""),
            "sentiment": record.get("sentiment", ""),
            "urgency": record.get("urgency", ""),
        }
        for record in feedback_records
    ]
    corroborating_context = hindsight_context or []
    prompt = f"""
You are the PulseLoop Root Cause Detective.

Analyze only the persisted feedback records below for this issue:
{issue}

Feedback records:
{json.dumps(evidence_records, ensure_ascii=False, indent=2)}

Matched Hindsight context:
{json.dumps(corroborating_context, ensure_ascii=False, indent=2)}

Return ONLY valid JSON with exactly these fields:
{{
    "issue": "The issue being investigated",
    "possible_root_cause": "A cautious hypothesis supported by the records",
    "supporting_feedback_ids": [1, 2],
    "supporting_evidence": ["Exact short excerpts copied from the records"],
    "confidence": "Low, Medium, or High",
    "evidence_gaps": ["What evidence is missing"],
    "recommended_investigation": ["A practical investigation step"]
}}

Rules:
- Use only the supplied records.
- supporting_feedback_ids must contain existing IDs from the records above.
- supporting_evidence must contain exact excerpts from those records.
- Do not invent feedback, IDs, customer details, or causes.
- Present the result as a hypothesis, not a proven fact.
- If evidence is insufficient, return confidence "Low", state the gaps, and avoid a definitive cause.
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "You identify cautious root-cause hypotheses from supplied "
                    "feedback. Return valid JSON only."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.2,
    )

    result = response.choices[0].message.content
    try:
        return json.loads(result)
    except (json.JSONDecodeError, TypeError):
        raise ValueError(
            "Groq returned invalid JSON for the root-cause analysis."
        )


def generate_product_roadmap(feedback_records, product_updates, observed_facts):
    """Generate evidence-grounded product roadmap recommendations."""

    client = get_groq_client()
    evidence_records = [
        {
            "id": record["id"],
            "feedback": record.get("feedback", ""),
            "summary": record.get("summary", ""),
            "theme": record.get("theme", ""),
            "sentiment": record.get("sentiment", ""),
            "urgency": record.get("urgency", ""),
            "category": record.get("category", ""),
        }
        for record in feedback_records
    ]
    prompt = f"""
You are the PulseLoop AI Product Roadmap Generator.

Use only the persisted data below to recommend product improvements.

Observed facts:
{json.dumps(observed_facts, ensure_ascii=False, indent=2)}

Feedback records:
{json.dumps(evidence_records, ensure_ascii=False, indent=2)}

Product updates:
{json.dumps(product_updates, ensure_ascii=False, indent=2)}

Return ONLY valid JSON with exactly this top-level field:
{{
    "recommendations": [
        {{
            "feature_or_improvement": "Short initiative title",
            "problem_addressed": "Problem supported by the records",
            "supporting_feedback_ids": [1, 2],
            "evidence_summary": "A concise summary grounded in the cited records",
            "priority": "High, Medium, or Low",
            "implementation_effort": "Low, Medium, or High",
            "expected_customer_impact": "A cautious, non-guaranteed impact statement",
            "suggested_timeframe": "A practical timeframe",
            "ai_confidence": "Low, Medium, or High"
        }}
    ]
}}

Rules:
- Use only the supplied records and observed facts.
- Every supporting_feedback_ids value must exist in the feedback records.
- Evidence summaries must be grounded in cited feedback.
- Do not invent customer counts, product updates, outcomes, or record IDs.
- Present recommendations as proposals, not confirmed decisions.
- Never guarantee impact or causality.
- If evidence is insufficient, return an empty recommendations list.
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "You generate cautious, evidence-grounded product roadmap "
                    "recommendations. Return valid JSON only."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.2,
    )

    result = response.choices[0].message.content
    try:
        return json.loads(result)
    except (json.JSONDecodeError, TypeError):
        raise ValueError(
            "Groq returned invalid JSON for the roadmap generator."
        )


def generate_executive_insights(feedback_records, product_updates):
    """Generate executive insights strictly from persisted project records."""

    client = get_groq_client()
    prompt = f"""
You are a customer feedback intelligence analyst for PulseLoop AI.

Use ONLY the records below. Do not invent facts or add external information.
Do not claim that product updates caused any observed changes.

Feedback records:
{json.dumps(feedback_records, ensure_ascii=False, indent=2)}

Product updates:
{json.dumps(product_updates, ensure_ascii=False, indent=2)}

Return ONLY valid JSON with these fields:
{{
    "executive_summary": "A concise summary grounded in the records",
    "key_findings": ["Specific findings supported by the records"],
    "recommended_actions": ["Practical prioritized recommendations"],
    "risks": ["Risks or evidence gaps to monitor"]
}}
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "You produce factual executive analysis from supplied records. "
                    "Return valid JSON only and never infer causality."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.2,
    )

    result = response.choices[0].message.content
    try:
        return json.loads(result)
    except (json.JSONDecodeError, TypeError):
        raise ValueError(
            "The AI returned an invalid executive insights response. Please try again."
        )
