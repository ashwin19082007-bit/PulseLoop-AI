import unittest
from datetime import datetime, timedelta

from intelligence_lab import (
    build_customer_timeline_rows,
    calculate_what_if,
    churn_risk_radar,
    customer_timeline,
    fix_priority_engine,
    issue_dna,
    parse_customer_ids,
)


def make_record(
    *,
    customer_id: str,
    feedback: str,
    theme: str,
    sentiment: str = "Negative",
    urgency: str = "High",
    days_ago: int = 0,
) -> dict:
    date = datetime(2026, 1, 20) - timedelta(days=days_ago)
    return {
        "date": date.isoformat(),
        "customer_id": customer_id,
        "feedback": feedback,
        "theme": theme,
        "sentiment": sentiment,
        "urgency": urgency,
        "summary": feedback,
    }


class IntelligenceLabTests(unittest.TestCase):
    def setUp(self):
        self.records = [
            make_record(
                customer_id="customer-1",
                feedback="Checkout takes too long to complete.",
                theme="Checkout Speed",
                days_ago=10,
            ),
            make_record(
                customer_id="customer-2",
                feedback="The checkout is very slow.",
                theme="Checkout Speed",
                days_ago=5,
            ),
            make_record(
                customer_id="customer-1",
                feedback="Checkout still freezes before payment.",
                theme="Checkout Speed",
                days_ago=1,
            ),
            make_record(
                customer_id="customer-3",
                feedback="Payment was declined unexpectedly.",
                theme="Payment Reliability",
                sentiment="Neutral",
                urgency="Medium",
                days_ago=2,
            ),
        ]

    def test_issue_dna_groups_related_feedback_without_mutating_records(self):
        original_count = len(self.records)
        groups = issue_dna(self.records)
        checkout = next(
            group for group in groups if group["issue"] == "Checkout Speed"
        )

        self.assertEqual(checkout["record_count"], 3)
        self.assertEqual(checkout["customer_count"], 2)
        self.assertEqual(len(self.records), original_count)

    def test_churn_radar_returns_risk_signals_for_repeat_negative_feedback(self):
        risks = churn_risk_radar(self.records)
        customer = next(
            risk for risk in risks if risk["customer_id"] == "customer-1"
        )

        self.assertEqual(customer["negative_count"], 2)
        self.assertEqual(customer["high_urgency_count"], 2)
        self.assertIn("risk signal", customer["signal"].casefold())

        single_risk = churn_risk_radar(
            [
                make_record(
                    customer_id="customer-4",
                    feedback="One high-priority negative report.",
                    theme="Checkout Speed",
                )
            ]
        )
        self.assertEqual(single_risk, [])

    def test_synthetic_customer_is_flagged_for_repeated_negative_high_urgency_feedback(
        self,
    ):
        synthetic_records = [
            {
                "date": "2026-01-10T09:00:00",
                "source": "Synthetic Test",
                "customer_id": "SYNTHETIC-CHURN-TEST-001",
                "feedback": (
                    "[SYNTHETIC TEST] Checkout repeatedly times out before "
                    "payment completes."
                ),
                "theme": "Checkout Speed - Synthetic Test",
                "sentiment": "Negative",
                "urgency": "High",
                "is_synthetic": True,
            },
            {
                "date": "2026-01-12T09:00:00",
                "source": "Synthetic Test",
                "customer_id": "SYNTHETIC-CHURN-TEST-001",
                "feedback": (
                    "[SYNTHETIC TEST] The checkout freezes on the payment "
                    "step every time."
                ),
                "theme": "Checkout Speed - Synthetic Test",
                "sentiment": "Negative",
                "urgency": "High",
                "is_synthetic": True,
            },
            {
                "date": "2026-01-14T09:00:00",
                "source": "Synthetic Test",
                "customer_id": "SYNTHETIC-CHURN-TEST-001",
                "feedback": (
                    "[SYNTHETIC TEST] Checkout payment is still failing and "
                    "blocks my purchase."
                ),
                "theme": "Checkout Speed - Synthetic Test",
                "sentiment": "Negative",
                "urgency": "High",
                "is_synthetic": True,
            },
        ]

        risks = churn_risk_radar(synthetic_records)
        synthetic_risk = next(
            risk
            for risk in risks
            if risk["customer_id"] == "SYNTHETIC-CHURN-TEST-001"
        )

        self.assertEqual(synthetic_risk["record_count"], 3)
        self.assertEqual(synthetic_risk["negative_count"], 3)
        self.assertEqual(synthetic_risk["high_urgency_count"], 3)
        self.assertEqual(synthetic_risk["risk_score"], 100)
        self.assertEqual(synthetic_risk["signal"], "High risk signal")
        self.assertTrue(all(record["is_synthetic"] for record in synthetic_records))

    def test_fix_priority_engine_returns_ranked_scores(self):
        priorities = fix_priority_engine(self.records)

        self.assertEqual(priorities[0]["issue"], "Checkout Speed")
        self.assertGreaterEqual(priorities[0]["priority_score"], 0)
        self.assertLessEqual(priorities[0]["priority_score"], 100)

    def test_frequent_urgent_persistent_issue_ranked_above_isolated_feedback(
        self,
    ):
        synthetic_records = [
            {
                "date": "2026-01-01T09:00:00",
                "customer_id": "SYNTHETIC-PRIORITY-CUSTOMER-1",
                "feedback": "[SYNTHETIC TEST] Checkout times out.",
                "theme": "Checkout Speed - Synthetic Test",
                "urgency": "High",
                "is_synthetic": True,
            },
            {
                "date": "2026-01-11T09:00:00",
                "customer_id": "SYNTHETIC-PRIORITY-CUSTOMER-2",
                "feedback": "[SYNTHETIC TEST] Checkout freezes.",
                "theme": "Checkout Speed - Synthetic Test",
                "urgency": "High",
                "is_synthetic": True,
            },
            {
                "date": "2026-01-21T09:00:00",
                "customer_id": "SYNTHETIC-PRIORITY-CUSTOMER-3",
                "feedback": "[SYNTHETIC TEST] Checkout payment fails.",
                "theme": "Checkout Speed - Synthetic Test",
                "urgency": "High",
                "is_synthetic": True,
            },
            {
                "date": "2026-01-21T10:00:00",
                "customer_id": "SYNTHETIC-PRIORITY-CUSTOMER-4",
                "feedback": (
                    "Billing invoice PDF displays an incorrect tax amount."
                ),
                "theme": "Notification Copy - Synthetic Test",
                "urgency": "Low",
                "is_synthetic": True,
            },
        ]

        priorities = fix_priority_engine(synthetic_records)
        recurring_issue = next(
            item
            for item in priorities
            if item["issue"] == "Checkout Speed - Synthetic Test"
        )
        minor_issue = next(
            item
            for item in priorities
            if item["issue"] == "Notification Copy - Synthetic Test"
        )

        self.assertEqual(recurring_issue["frequency_score"], 45)
        self.assertEqual(recurring_issue["urgency_score"], 90)
        self.assertEqual(recurring_issue["persistence_score"], 100)
        self.assertEqual(recurring_issue["impact_score"], 60)
        self.assertEqual(recurring_issue["priority_score"], 72)
        self.assertEqual(minor_issue["frequency_score"], 15)
        self.assertEqual(minor_issue["urgency_score"], 0)
        self.assertEqual(minor_issue["persistence_score"], 0)
        self.assertEqual(minor_issue["impact_score"], 20)
        self.assertEqual(minor_issue["priority_score"], 8)
        self.assertGreater(
            recurring_issue["priority_score"],
            minor_issue["priority_score"],
        )
        self.assertTrue(
            all(record["is_synthetic"] for record in synthetic_records)
        )

    def test_customer_timeline_includes_relevant_product_updates(self):
        timeline = customer_timeline(
            self.records,
            [
                {
                    "date": "2026-01-15",
                    "update": "Optimized checkout.",
                    "theme": "Checkout Speed",
                }
            ],
            "customer-1",
        )

        self.assertEqual(len(timeline["feedback"]), 2)
        self.assertEqual(len(timeline["product_updates"]), 1)

    def test_customer_timeline_filters_multiple_customers_and_orders_events(self):
        synthetic_records = [
            {
                "date": "2026-02-10T09:00:00",
                "customer_id": "SYNTHETIC-TIMELINE-A",
                "feedback": "[SYNTHETIC TEST] Checkout failed again.",
                "theme": "Checkout Speed - Synthetic Test",
                "summary": "[SYNTHETIC TEST] Repeated checkout failure.",
                "sentiment": "Negative",
                "urgency": "High",
                "is_synthetic": True,
            },
            {
                "date": "2026-02-01T09:00:00",
                "customer_id": "SYNTHETIC-TIMELINE-A",
                "feedback": "[SYNTHETIC TEST] Checkout is slow.",
                "theme": "Checkout Speed - Synthetic Test",
                "summary": "[SYNTHETIC TEST] Slow checkout.",
                "sentiment": "Negative",
                "urgency": "Medium",
                "is_synthetic": True,
            },
            {
                "date": "2026-02-05T09:00:00",
                "customer_id": "SYNTHETIC-TIMELINE-B",
                "feedback": "[SYNTHETIC TEST] Mobile app freezes.",
                "theme": "Mobile App Stability - Synthetic Test",
                "summary": "[SYNTHETIC TEST] Mobile app freeze.",
                "sentiment": "Negative",
                "urgency": "High",
                "is_synthetic": True,
            },
        ]
        synthetic_updates = [
            {
                "date": "2026-02-07",
                "update": "[SYNTHETIC TEST] Optimized checkout.",
                "theme": "Checkout Speed - Synthetic Test",
                "is_synthetic": True,
            },
            {
                "date": "2026-02-06",
                "update": "[SYNTHETIC TEST] Improved mobile stability.",
                "theme": "Mobile App Stability - Synthetic Test",
                "is_synthetic": True,
            },
            {
                "date": "2026-02-08",
                "update": "[SYNTHETIC TEST] Changed billing labels.",
                "theme": "Billing - Synthetic Test",
                "is_synthetic": True,
            },
        ]

        timeline = customer_timeline(
            synthetic_records,
            synthetic_updates,
            "SYNTHETIC-TIMELINE-A",
        )
        rows = build_customer_timeline_rows(timeline)

        self.assertEqual(
            [record["customer_id"] for record in timeline["feedback"]],
            ["SYNTHETIC-TIMELINE-A", "SYNTHETIC-TIMELINE-A"],
        )
        self.assertNotIn(
            "SYNTHETIC-TIMELINE-B",
            [record["customer_id"] for record in timeline["feedback"]],
        )
        self.assertEqual(
            [update["theme"] for update in timeline["product_updates"]],
            ["Checkout Speed - Synthetic Test"],
        )
        self.assertEqual(
            [row["Date"] for row in rows],
            [
                "2026-02-01T09:00:00",
                "2026-02-07",
                "2026-02-10T09:00:00",
            ],
        )
        self.assertEqual(
            [row["Type"] for row in rows],
            ["Feedback", "Related product update", "Feedback"],
        )
        self.assertTrue(
            all(
                record["is_synthetic"]
                for record in synthetic_records
            )
        )
        self.assertTrue(
            all(update["is_synthetic"] for update in synthetic_updates)
        )

    def test_customer_timeline_distinguishes_explicit_and_theme_related_updates(
        self,
    ):
        records = [
            {
                "date": "2026-02-01T09:00:00",
                "customer_id": "SYNTHETIC-CUSTOMER-A",
                "feedback": "[SYNTHETIC TEST] Checkout is slow.",
                "theme": "Checkout Speed - Synthetic Test",
                "is_synthetic": True,
            }
        ]
        updates = [
            {
                "id": 1,
                "date": "2026-02-02",
                "update": "[SYNTHETIC TEST] Explicitly associated update.",
                "theme": "Checkout Speed - Synthetic Test",
                "created_at": "2026-02-02T09:00:00",
                "is_synthetic": True,
            },
            {
                "id": 2,
                "date": "2026-02-03",
                "update": "[SYNTHETIC TEST] Theme-related update.",
                "theme": "Checkout Speed - Synthetic Test",
                "created_at": "2026-02-03T09:00:00",
                "is_synthetic": True,
            },
        ]
        associations = {
            "1": ["SYNTHETIC-CUSTOMER-A"]
        }

        timeline = customer_timeline(
            records,
            updates,
            "SYNTHETIC-CUSTOMER-A",
            associations,
        )
        rows = build_customer_timeline_rows(timeline)

        self.assertEqual(
            [row["Type"] for row in rows],
            [
                "Feedback",
                "Customer-specific product update",
                "Related product update",
            ],
        )
        self.assertEqual(
            [row["Relationship"] for row in rows[1:]],
            ["Explicitly associated", "Theme-matched only"],
        )

    def test_parse_customer_ids_only_keeps_explicit_values(self):
        self.assertEqual(
            parse_customer_ids(" customer-2,customer-1, customer-2, "),
            ["customer-1", "customer-2"],
        )
        self.assertEqual(parse_customer_ids(" , "), [])

    def test_customer_timeline_returns_empty_for_customer_without_feedback(self):
        timeline = customer_timeline(
            self.records,
            [
                {
                    "date": "2026-01-15",
                    "update": "Optimized checkout.",
                    "theme": "Checkout Speed",
                }
            ],
            "SYNTHETIC-TIMELINE-NO-FEEDBACK",
        )

        self.assertEqual(timeline["feedback"], [])
        self.assertEqual(timeline["product_updates"], [])
        self.assertEqual(build_customer_timeline_rows(timeline), [])

    def test_customer_timeline_handles_unknown_customer(self):
        timeline = customer_timeline(
            self.records,
            [
                {
                    "date": "2026-01-15",
                    "update": "Optimized checkout.",
                    "theme": "Checkout Speed",
                }
            ],
            "UNKNOWN-CUSTOMER",
        )

        self.assertEqual(timeline["customer_id"], "UNKNOWN-CUSTOMER")
        self.assertEqual(timeline["feedback"], [])
        self.assertEqual(timeline["product_updates"], [])

    def test_customer_timeline_handles_missing_dates_and_customer_ids(self):
        records = [
            {
                "date": None,
                "customer_id": "SYNTHETIC-TIMELINE-MISSING-DATE",
                "feedback": "[SYNTHETIC TEST] Feedback without a date.",
                "theme": "Checkout Speed - Synthetic Test",
                "summary": "[SYNTHETIC TEST] Missing-date feedback.",
                "is_synthetic": True,
            },
            {
                "date": "2026-02-01T09:00:00",
                "customer_id": None,
                "feedback": "[SYNTHETIC TEST] Feedback without a customer ID.",
                "theme": "Checkout Speed - Synthetic Test",
                "is_synthetic": True,
            },
            {
                "date": "2026-01-31T09:00:00",
                "customer_id": "SYNTHETIC-TIMELINE-MISSING-DATE",
                "feedback": "[SYNTHETIC TEST] Feedback with a date.",
                "theme": "Checkout Speed - Synthetic Test",
                "summary": "[SYNTHETIC TEST] Dated feedback.",
                "is_synthetic": True,
            },
        ]
        updates = [
            {
                "date": None,
                "update": "[SYNTHETIC TEST] Update without a date.",
                "theme": "Checkout Speed - Synthetic Test",
                "is_synthetic": True,
            }
        ]

        timeline = customer_timeline(
            records,
            updates,
            "SYNTHETIC-TIMELINE-MISSING-DATE",
        )
        rows = build_customer_timeline_rows(timeline)

        self.assertEqual(len(timeline["feedback"]), 2)
        self.assertEqual(len(timeline["product_updates"]), 1)
        self.assertEqual(
            [row["Date"] for row in rows],
            [
                "2026-01-31T09:00:00",
                "Date unavailable",
                "Date unavailable",
            ],
        )
        self.assertTrue(
            all(record["is_synthetic"] for record in records)
        )

    def test_feedback_without_customer_id_is_not_assigned(self):
        from intelligence_lab import feedback_without_customer_id

        records = [
            {
                "customer_id": None,
                "feedback": "[SYNTHETIC TEST] Missing customer.",
                "is_synthetic": True,
            },
            {
                "customer_id": "  ",
                "feedback": "[SYNTHETIC TEST] Blank customer.",
                "is_synthetic": True,
            },
            {
                "customer_id": "SYNTHETIC-CUSTOMER",
                "feedback": "[SYNTHETIC TEST] Assigned customer.",
                "is_synthetic": True,
            },
        ]

        missing = feedback_without_customer_id(records)

        self.assertEqual(len(missing), 2)
        self.assertNotIn("SYNTHETIC-CUSTOMER", [item["customer_id"] for item in missing])

    def test_what_if_outputs_are_estimates_and_bounded(self):
        estimate = calculate_what_if(self.records[:3], 25)

        self.assertEqual(estimate["estimated_feedback_reduction"], 0.8)
        self.assertEqual(estimate["estimated_remaining_feedback"], 2.2)
        self.assertEqual(estimate["reduction_percent"], 25)

        bounded = calculate_what_if(self.records[:3], 150)
        self.assertEqual(bounded["reduction_percent"], 150)
        self.assertEqual(bounded["estimated_feedback_reduction"], 3.0)

    def test_what_if_results_for_requested_reduction_percentages(self):
        records = [
            {
                "customer_id": "SYNTHETIC-WHAT-IF-1",
                "feedback": "[SYNTHETIC TEST] Negative feedback one.",
                "sentiment": "Negative",
                "urgency": "High",
            },
            {
                "customer_id": "SYNTHETIC-WHAT-IF-2",
                "feedback": "[SYNTHETIC TEST] Negative feedback two.",
                "sentiment": "Negative",
                "urgency": "High",
            },
            {
                "customer_id": "SYNTHETIC-WHAT-IF-3",
                "feedback": "[SYNTHETIC TEST] Negative feedback three.",
                "sentiment": "Negative",
                "urgency": "Medium",
            },
            {
                "customer_id": "SYNTHETIC-WHAT-IF-1",
                "feedback": "[SYNTHETIC TEST] Negative feedback four.",
                "sentiment": "Negative",
                "urgency": "Low",
            },
        ]
        expected = {
            0: (0.0, 0.0, 0.0, 4.0),
            25: (1.0, 0.8, 0.5, 3.0),
            50: (2.0, 1.5, 1.0, 2.0),
            75: (3.0, 2.2, 1.5, 1.0),
            100: (4.0, 3.0, 2.0, 0.0),
        }

        for percentage, values in expected.items():
            with self.subTest(percentage=percentage):
                estimate = calculate_what_if(records, percentage)
                self.assertEqual(
                    (
                        estimate["estimated_feedback_reduction"],
                        estimate["estimated_customer_reduction"],
                        estimate["estimated_high_urgency_reduction"],
                        estimate["estimated_remaining_feedback"],
                    ),
                    values,
                )

    def test_what_if_edge_cases(self):
        zero_negative = [
            {
                "customer_id": "SYNTHETIC-WHAT-IF-ZERO",
                "feedback": "[SYNTHETIC TEST] Positive feedback.",
                "sentiment": "Positive",
                "urgency": "Low",
            }
        ]
        one_negative = [
            {
                "customer_id": "SYNTHETIC-WHAT-IF-ONE",
                "feedback": "[SYNTHETIC TEST] One negative feedback.",
                "sentiment": "Negative",
                "urgency": "High",
            }
        ]
        small_dataset = [
            {
                "customer_id": "SYNTHETIC-WHAT-IF-SMALL",
                "feedback": "[SYNTHETIC TEST] Small dataset feedback.",
                "sentiment": "Negative",
                "urgency": "Medium",
            },
            {
                "customer_id": "SYNTHETIC-WHAT-IF-SMALL",
                "feedback": "[SYNTHETIC TEST] Second small dataset feedback.",
                "sentiment": "Negative",
                "urgency": "Low",
            },
        ]

        zero = calculate_what_if(zero_negative, 50)
        one = calculate_what_if(one_negative, 50)
        small = calculate_what_if(small_dataset, 50)
        empty = calculate_what_if([], 50)

        self.assertEqual(zero["current_feedback_records"], 0)
        self.assertEqual(zero["current_affected_customers"], 0)
        self.assertEqual(zero["current_high_urgency_records"], 0)
        self.assertEqual(zero["estimated_feedback_reduction"], 0.0)
        self.assertEqual(zero["estimated_remaining_feedback"], 0.0)

        self.assertEqual(one["current_feedback_records"], 1)
        self.assertEqual(one["current_affected_customers"], 1)
        self.assertEqual(one["current_high_urgency_records"], 1)
        self.assertEqual(one["estimated_feedback_reduction"], 0.5)
        self.assertEqual(one["estimated_remaining_feedback"], 0.5)

        self.assertEqual(small["current_feedback_records"], 2)
        self.assertEqual(small["estimated_feedback_reduction"], 1.0)
        self.assertEqual(small["estimated_customer_reduction"], 0.5)
        self.assertEqual(small["estimated_remaining_feedback"], 1.0)

        self.assertEqual(empty["current_feedback_records"], 0)
        self.assertEqual(empty["current_affected_customers"], 0)
        self.assertEqual(empty["current_high_urgency_records"], 0)
        self.assertEqual(empty["estimated_feedback_reduction"], 0.0)
        self.assertEqual(empty["estimated_customer_reduction"], 0.0)
        self.assertEqual(empty["estimated_high_urgency_reduction"], 0.0)
        self.assertEqual(empty["estimated_remaining_feedback"], 0.0)


if __name__ == "__main__":
    unittest.main()
