import unittest

from decision_memory import validate_decision_input


class DecisionMemoryValidationTests(unittest.TestCase):
    def valid_decision(self):
        return {
            "title": "Improve checkout",
            "description": "Improve payment-step reliability.",
            "rationale": "Repeated feedback reports failures.",
            "decision_date": "2026-01-03",
            "status": "Approved",
            "outcome_notes": "",
        }

    def test_valid_decision_is_normalized(self):
        decision, feedback_ids, update_ids = validate_decision_input(
            self.valid_decision(),
            [2, 1],
            [4, 3],
        )

        self.assertEqual(decision["title"], "Improve checkout")
        self.assertEqual(feedback_ids, [1, 2])
        self.assertEqual(update_ids, [3, 4])

    def test_invalid_date_is_rejected(self):
        decision = self.valid_decision()
        decision["decision_date"] = "01/03/2026"

        with self.assertRaisesRegex(ValueError, "ISO date"):
            validate_decision_input(decision, [], [])

    def test_invalid_status_is_rejected(self):
        decision = self.valid_decision()
        decision["status"] = "Unknown"

        with self.assertRaisesRegex(ValueError, "status is invalid"):
            validate_decision_input(decision, [], [])

    def test_duplicate_links_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            validate_decision_input(
                self.valid_decision(),
                [1, 1],
                [],
            )

    def test_missing_required_field_is_rejected(self):
        decision = self.valid_decision()
        decision["rationale"] = " "

        with self.assertRaisesRegex(ValueError, "rationale"):
            validate_decision_input(decision, [], [])


if __name__ == "__main__":
    unittest.main()
