import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class RoadmapUiTests(unittest.TestCase):
    def test_page_displays_valid_roadmap_and_supporting_records(self):
        records = [
            {
                "id": 201,
                "date": "2026-01-01T09:00:00",
                "source": "Synthetic Test",
                "feedback": "Checkout times out before payment completes.",
                "customer_id": "SYNTHETIC-ROADMAP-1",
                "sentiment": "Negative",
                "category": "Performance",
                "theme": "Checkout Speed - Synthetic Test",
                "summary": "Checkout timeout.",
                "urgency": "High",
                "action": "Investigate.",
                "created_at": "2026-01-01T09:00:00",
            },
            {
                "id": 202,
                "date": "2026-01-02T09:00:00",
                "source": "Synthetic Test",
                "feedback": "The payment page freezes during checkout.",
                "customer_id": "SYNTHETIC-ROADMAP-2",
                "sentiment": "Negative",
                "category": "Bug",
                "theme": "Checkout Speed - Synthetic Test",
                "summary": "Payment page freeze.",
                "urgency": "High",
                "action": "Investigate.",
                "created_at": "2026-01-02T09:00:00",
            },
        ]
        response = {
            "recommendations": [
                {
                    "feature_or_improvement": "Harden payment-step reliability",
                    "problem_addressed": "Checkout and payment-step failures.",
                    "supporting_feedback_ids": [201, 202],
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

        app = AppTest.from_file(
            str(Path(__file__).resolve().parents[1] / "app.py")
        )
        app.session_state["feedback_history"] = records
        app.session_state["product_updates"] = []

        with patch(
            "analyzer.generate_product_roadmap",
            return_value=response,
        ):
            app.run(timeout=15)
            app.switch_page(
                "app_pages/roadmap_generator.py"
            ).run(timeout=15)
            app.button[0].click().run()

        assert not app.exception, app.exception
        assert any(
            "AI roadmap proposals" in item.value
            for item in app.subheader
        )
        assert any(
            "Feedback #201" in item.label
            for item in app.expander
        )
        assert any(
            "Feedback #202" in item.label
            for item in app.expander
        )

    def test_empty_database_shows_empty_state(self):
        app = AppTest.from_file(
            str(Path(__file__).resolve().parents[1] / "app.py")
        )
        app.session_state["feedback_history"] = []
        app.session_state["product_updates"] = []
        app.run(timeout=15)
        app.switch_page("app_pages/roadmap_generator.py").run(timeout=15)

        assert not app.exception, app.exception
        assert any(
            "Add feedback before generating" in item.value
            for item in app.info
        )

    def test_insufficient_evidence_shows_clear_state(self):
        records = [
            {
                "id": 301,
                "date": "2026-01-01T09:00:00",
                "source": "Synthetic Test",
                "feedback": "Checkout times out.",
                "customer_id": "SYNTHETIC-ROADMAP-ONE",
                "sentiment": "Negative",
                "category": "Performance",
                "theme": "Checkout Speed - Synthetic Test",
                "summary": "Checkout timeout.",
                "urgency": "High",
                "action": "Investigate.",
                "created_at": "2026-01-01T09:00:00",
            }
        ]
        app = AppTest.from_file(
            str(Path(__file__).resolve().parents[1] / "app.py")
        )
        app.session_state["feedback_history"] = records
        app.session_state["product_updates"] = []
        app.run(timeout=15)
        app.switch_page("app_pages/roadmap_generator.py").run(timeout=15)

        assert not app.exception, app.exception
        assert any(
            "Insufficient evidence" in item.value
            for item in app.info
        )
        assert not app.button

    def test_root_cause_navigation_remains_available(self):
        app = AppTest.from_file(
            str(Path(__file__).resolve().parents[1] / "app.py")
        )
        app.run(timeout=15)
        app.switch_page(
            "app_pages/root_cause_detective.py"
        ).run(timeout=15)

        assert not app.exception, app.exception
        assert any(
            "Root Cause Detective" in item.value
            for item in app.title
        )


if __name__ == "__main__":
    unittest.main()
