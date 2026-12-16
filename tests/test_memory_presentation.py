import unittest

from memory_presentation import (
    classify_theme,
    deduplicate_recall_results,
    group_recall_by_theme,
)


class MemoryPresentationTests(unittest.TestCase):
    def test_near_duplicate_results_are_removed_only_from_presentation(self):
        recalled = [
            {
                "text": "Checkout is very slow and takes too long to complete.",
                "metadata": {"customer_id": "customer-1"},
            },
            {
                "text": "Checkout is very slow and takes too long to complete!",
                "metadata": {"customer_id": "customer-2"},
            },
            {
                "text": "The mobile app crashes after opening my profile.",
                "metadata": {"customer_id": "customer-3"},
            },
        ]

        deduplicated = deduplicate_recall_results(recalled)

        self.assertEqual(len(deduplicated), 2)
        self.assertEqual(len(recalled), 3)

    def test_related_complaints_are_grouped_with_record_and_customer_counts(self):
        recalled = [
            {
                "text": "Checkout is slow.",
                "metadata": {"customer_id": "customer-1"},
            },
            {
                "text": "The checkout takes too long.",
                "metadata": {"customer_id": "customer-2"},
            },
            {
                "text": "Payment failed twice.",
                "metadata": {"customer_id": "customer-3"},
            },
            {
                "text": "The app crashes on Android.",
                "metadata": {"customer_id": "customer-4"},
            },
        ]

        groups = group_recall_by_theme(recalled)
        by_theme = {group["theme"]: group for group in groups}

        self.assertEqual(by_theme["Checkout Speed"]["record_count"], 2)
        self.assertEqual(by_theme["Checkout Speed"]["customer_count"], 2)
        self.assertTrue(by_theme["Checkout Speed"]["recurring"])
        self.assertEqual(by_theme["Payment Reliability"]["record_count"], 1)
        self.assertFalse(by_theme["Payment Reliability"]["recurring"])
        self.assertEqual(
            classify_theme("The mobile app freezes on iOS."),
            "Mobile App Stability",
        )

    def test_unrelated_issue_is_distinct_from_recurring_issue(self):
        groups = group_recall_by_theme(
            [
                {
                    "text": "The notification email wording is confusing.",
                    "metadata": {"customer_id": "customer-1"},
                }
            ]
        )

        self.assertEqual(groups[0]["theme"], "Other / Unrelated")
        self.assertFalse(groups[0]["recurring"])

    def test_customer_counts_use_persisted_records_when_recall_metadata_is_missing(
        self,
    ):
        groups = group_recall_by_theme(
            [
                {
                    "text": "Checkout is slow and takes too long.",
                    "metadata": {},
                }
            ],
            [
                {
                    "feedback": "Checkout is slow and takes too long.",
                    "customer_id": "customer-1",
                }
            ],
        )

        self.assertEqual(groups[0]["customer_count"], 1)


if __name__ == "__main__":
    unittest.main()
