import unittest

from roadmap_generator import (
    build_observed_facts,
    has_sufficient_roadmap_evidence,
    validate_roadmap_response,
)


def make_record(
    feedback_id: int,
    feedback: str,
    theme: str,
    sentiment: str = "Negative",
    urgency: str = "High",
) -> dict:
    return {
        "id": feedback_id,
        "feedback": feedback,
        "summary": feedback,
        "theme": theme,
        "sentiment": sentiment,
        "urgency": urgency,
        "category": "Performance",
        "customer_id": f"customer-{feedback_id}",
    }


class RoadmapGeneratorTests(unittest.TestCase):
    def setUp(self):
        self.records = [
            make_record(
                1,
                "Checkout times out before payment completes.",
                "Checkout Speed",
            ),
            make_record(
                2,
                "The payment page freezes during checkout.",
                "Checkout Speed",
            ),
        ]
        self.product_updates = [
            {
                "id": 1,
                "date": "2026-01-15",
                "theme": "Checkout Speed",
                "update": "Optimized checkout loading.",
            }
        ]
        self.valid_response = {
            "recommendations": [
                {
                    "feature_or_improvement": "Harden payment-step reliability",
                    "problem_addressed": "Checkout and payment-step failures.",
                    "supporting_feedback_ids": [1, 2],
                    "evidence_summary": (
                        "Customers report checkout timeouts and payment page freezes."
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

    def test_valid_roadmap_response_is_accepted(self):
        result = validate_roadmap_response(
            self.valid_response,
            self.records,
        )

        self.assertEqual(
            result["recommendations"][0]["supporting_feedback_ids"],
            [1, 2],
        )
        self.assertEqual(
            [record["id"] for record in result["recommendations"][0]["supporting_records"]],
            [1, 2],
        )

    def test_unknown_feedback_id_is_rejected(self):
        response = {
            "recommendations": [
                {
                    **self.valid_response["recommendations"][0],
                    "supporting_feedback_ids": [1, 999],
                }
            ]
        }

        with self.assertRaisesRegex(ValueError, "does not exist"):
            validate_roadmap_response(response, self.records)

    def test_missing_required_field_is_rejected(self):
        recommendation = dict(
            self.valid_response["recommendations"][0]
        )
        del recommendation["suggested_timeframe"]
        response = {"recommendations": [recommendation]}

        with self.assertRaisesRegex(ValueError, "missing or unexpected fields"):
            validate_roadmap_response(response, self.records)

    def test_evidence_must_match_supporting_records(self):
        response = {
            "recommendations": [
                {
                    **self.valid_response["recommendations"][0],
                    "evidence_summary": (
                        "A database outage always occurs at 3 PM."
                    ),
                }
            ]
        }

        with self.assertRaisesRegex(ValueError, "does not match"):
            validate_roadmap_response(response, self.records)

    def test_invalid_priority_is_rejected(self):
        response = {
            "recommendations": [
                {
                    **self.valid_response["recommendations"][0],
                    "priority": "Critical",
                }
            ]
        }

        with self.assertRaisesRegex(ValueError, "invalid priority"):
            validate_roadmap_response(response, self.records)

    def test_empty_database_is_insufficient_evidence(self):
        self.assertFalse(has_sufficient_roadmap_evidence([]))

    def test_one_record_is_insufficient_evidence(self):
        self.assertFalse(
            has_sufficient_roadmap_evidence(self.records[:1])
        )

    def test_two_distinct_records_are_sufficient_evidence(self):
        self.assertTrue(
            has_sufficient_roadmap_evidence(self.records)
        )

    def test_observed_facts_come_only_from_supplied_records(self):
        facts = build_observed_facts(self.records, self.product_updates)

        self.assertEqual(facts["feedback_record_count"], 2)
        self.assertEqual(facts["affected_customer_count"], 2)
        self.assertEqual(facts["product_update_count"], 1)
        self.assertEqual(facts["theme_counts"], {"Checkout Speed": 2})
        self.assertEqual(facts["urgency_counts"], {"High": 2})
        self.assertEqual(
            facts["resolution_status"],
            "Not available in the existing feedback schema",
        )


if __name__ == "__main__":
    unittest.main()
