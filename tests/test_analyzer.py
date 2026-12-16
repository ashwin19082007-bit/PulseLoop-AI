import unittest
from types import SimpleNamespace
from unittest.mock import patch

from analyzer import analyze_root_cause, generate_product_roadmap


class RootCauseAnalyzerTests(unittest.TestCase):
    def setUp(self):
        self.records = [
            {
                "id": 1,
                "feedback": "Checkout times out.",
                "summary": "Checkout timeout.",
                "theme": "Checkout Speed",
                "category": "Performance",
                "sentiment": "Negative",
                "urgency": "High",
            },
            {
                "id": 2,
                "feedback": "Payment page freezes.",
                "summary": "Payment freeze.",
                "theme": "Checkout Speed",
                "category": "Bug",
                "sentiment": "Negative",
                "urgency": "High",
            },
        ]
        self.valid_response = {
            "issue": "Checkout Speed",
            "possible_root_cause": "A payment-step timeout may be involved.",
            "supporting_feedback_ids": [1, 2],
            "supporting_evidence": [
                "Checkout times out.",
                "Payment page freezes.",
            ],
            "confidence": "Medium",
            "evidence_gaps": ["Server logs are unavailable."],
            "recommended_investigation": [
                "Review payment-step latency."
            ],
        }

    def test_valid_structured_response_is_parsed(self):
        response = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=__import__("json").dumps(self.valid_response)
                    )
                )
            ]
        )

        with patch("analyzer.get_groq_client") as get_client:
            get_client.return_value.chat.completions.create.return_value = response
            result = analyze_root_cause(
                "Checkout Speed",
                self.records,
                ["Matched Hindsight context."],
            )

        self.assertEqual(result, self.valid_response)

    def test_invalid_json_is_rejected(self):
        response = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="not valid JSON")
                )
            ]
        )

        with patch("analyzer.get_groq_client") as get_client:
            get_client.return_value.chat.completions.create.return_value = response
            with self.assertRaisesRegex(ValueError, "invalid JSON"):
                analyze_root_cause("Checkout Speed", self.records)

    def test_groq_api_failure_is_propagated(self):
        with patch("analyzer.get_groq_client") as get_client:
            get_client.return_value.chat.completions.create.side_effect = RuntimeError(
                "Groq unavailable"
            )
            with self.assertRaisesRegex(RuntimeError, "Groq unavailable"):
                analyze_root_cause("Checkout Speed", self.records)

    def test_valid_product_roadmap_response_is_parsed(self):
        roadmap = {
            "recommendations": [
                {
                    "feature_or_improvement": "Improve payment reliability",
                    "problem_addressed": "Checkout and payment failures.",
                    "supporting_feedback_ids": [1, 2],
                    "evidence_summary": (
                        "Customers report checkout timeouts and payment freezes."
                    ),
                    "priority": "High",
                    "implementation_effort": "Medium",
                    "expected_customer_impact": (
                        "May reduce checkout interruptions."
                    ),
                    "suggested_timeframe": "Next planning cycle",
                    "ai_confidence": "Medium",
                }
            ]
        }
        response = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=__import__("json").dumps(roadmap)
                    )
                )
            ]
        )

        with patch("analyzer.get_groq_client") as get_client:
            get_client.return_value.chat.completions.create.return_value = response
            result = generate_product_roadmap(
                self.records,
                [],
                {"feedback_record_count": 2},
            )

        self.assertEqual(result, roadmap)

    def test_invalid_product_roadmap_json_is_rejected(self):
        response = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="not valid JSON")
                )
            ]
        )

        with patch("analyzer.get_groq_client") as get_client:
            get_client.return_value.chat.completions.create.return_value = response
            with self.assertRaisesRegex(ValueError, "invalid JSON"):
                generate_product_roadmap(self.records, [], {})

    def test_product_roadmap_groq_failure_is_propagated(self):
        with patch("analyzer.get_groq_client") as get_client:
            get_client.return_value.chat.completions.create.side_effect = RuntimeError(
                "Groq unavailable"
            )
            with self.assertRaisesRegex(RuntimeError, "Groq unavailable"):
                generate_product_roadmap(self.records, [], {})


if __name__ == "__main__":
    unittest.main()
