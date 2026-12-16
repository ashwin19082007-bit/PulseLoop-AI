import unittest
from datetime import date

from analytics import (
    calculate_metrics,
    comparison_metrics,
    feedback_dataframe,
    feedback_trends,
)


class AnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.records = [
            {
                "date": "2026-01-01T10:00:00",
                "source": "Support",
                "feedback": "Slow.",
                "customer_id": "one",
                "sentiment": "Negative",
                "category": "Performance",
                "theme": "Speed",
                "summary": "Slow.",
                "urgency": "High",
                "action": "Improve speed.",
                "created_at": "2026-01-01T10:00:00",
            },
            {
                "date": "2026-02-01T10:00:00",
                "source": "Survey",
                "feedback": "Much faster.",
                "customer_id": "two",
                "sentiment": "Positive",
                "category": "Performance",
                "theme": "Speed",
                "summary": "Faster.",
                "urgency": "Low",
                "action": "Continue monitoring.",
                "created_at": "2026-02-01T10:00:00",
            },
        ]

    def test_metrics_are_derived_from_records(self):
        self.assertEqual(
            calculate_metrics(self.records),
            {
                "total": 2,
                "positive": 1,
                "negative": 1,
                "high_urgency": 1,
            },
        )

    def test_comparison_uses_only_the_requested_window_and_theme(self):
        dataframe = feedback_dataframe(self.records)
        before, after = comparison_metrics(
            dataframe,
            date(2026, 1, 16),
            30,
            "Speed",
        )
        self.assertEqual(before["total"], 1)
        self.assertEqual(after["total"], 1)
        self.assertEqual(before["negative"], 1)
        self.assertEqual(after["positive"], 1)

    def test_trends_group_by_day(self):
        dataframe = feedback_dataframe(self.records)
        trends = feedback_trends(dataframe)
        self.assertEqual(trends["feedback_count"].tolist(), [1, 1])


if __name__ == "__main__":
    unittest.main()
