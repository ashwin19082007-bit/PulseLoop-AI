import unittest

from root_cause import has_sufficient_evidence, validate_root_cause_response


def make_record(
    feedback_id: int,
    feedback: str,
    summary: str,
) -> dict:
    return {
        "id": feedback_id,
        "feedback": feedback,
        "summary": summary,
        "theme": "Checkout Speed",
        "category": "Performance",
        "sentiment": "Negative",
        "urgency": "High",
    }


class RootCauseTests(unittest.TestCase):
    def setUp(self):
        self.records = [
            make_record(
                1,
                "Checkout times out before payment completes.",
                "Checkout timeout blocks payment.",
            ),
            make_record(
                2,
                "The payment page freezes during checkout.",
                "Payment page freeze.",
            ),
        ]
        self.valid_response = {
            "issue": "Checkout Speed",
            "possible_root_cause": (
                "The payment step may be blocked by a timeout or rendering problem."
            ),
            "supporting_feedback_ids": [1, 2],
            "supporting_evidence": [
                "Checkout times out before payment completes.",
                "The payment page freezes during checkout.",
            ],
            "confidence": "Medium",
            "evidence_gaps": ["Server logs and browser diagnostics are unavailable."],
            "recommended_investigation": [
                "Compare payment-step latency across browsers."
            ],
        }

    def test_valid_structured_response_is_accepted(self):
        result = validate_root_cause_response(
            self.valid_response,
            self.records,
        )

        self.assertEqual(result["supporting_feedback_ids"], [1, 2])
        self.assertEqual(
            [record["id"] for record in result["supporting_records"]],
            [1, 2],
        )

    def test_missing_required_field_is_rejected(self):
        response = dict(self.valid_response)
        del response["evidence_gaps"]

        with self.assertRaisesRegex(ValueError, "missing required fields"):
            validate_root_cause_response(response, self.records)

    def test_unknown_feedback_id_is_rejected(self):
        response = dict(self.valid_response)
        response["supporting_feedback_ids"] = [1, 999]

        with self.assertRaisesRegex(ValueError, "not in the selected records"):
            validate_root_cause_response(response, self.records)

    def test_evidence_must_match_referenced_records(self):
        response = dict(self.valid_response)
        response["supporting_evidence"] = [
            "The database always fails at exactly 3 PM."
        ]

        with self.assertRaisesRegex(ValueError, "does not match"):
            validate_root_cause_response(response, self.records)

    def test_empty_database_is_insufficient_evidence(self):
        self.assertFalse(has_sufficient_evidence([]))

    def test_one_record_is_insufficient_evidence(self):
        self.assertFalse(has_sufficient_evidence(self.records[:1]))

    def test_two_distinct_records_are_sufficient_evidence(self):
        self.assertTrue(has_sufficient_evidence(self.records))

    def test_duplicate_feedback_records_are_insufficient_evidence(self):
        duplicate = dict(self.records[1])
        duplicate["id"] = 3
        duplicate["feedback"] = self.records[0]["feedback"]
        duplicate["summary"] = self.records[0]["summary"]

        self.assertFalse(has_sufficient_evidence([self.records[0], duplicate]))


if __name__ == "__main__":
    unittest.main()
