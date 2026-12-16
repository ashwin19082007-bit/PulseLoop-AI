import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class RootCauseUiTests(unittest.TestCase):
    def test_page_displays_valid_evidence_and_hypothesis(self):
        records = [
            {
                "id": 101,
                "date": "2026-01-01T09:00:00",
                "source": "Synthetic Test",
                "feedback": "Checkout times out before payment completes.",
                "customer_id": "SYNTHETIC-ROOT-CAUSE-1",
                "sentiment": "Negative",
                "category": "Performance",
                "theme": "Checkout Speed - Synthetic Test",
                "summary": "Checkout timeout.",
                "urgency": "High",
                "action": "Investigate.",
                "created_at": "2026-01-01T09:00:00",
            },
            {
                "id": 102,
                "date": "2026-01-02T09:00:00",
                "source": "Synthetic Test",
                "feedback": "The payment page freezes during checkout.",
                "customer_id": "SYNTHETIC-ROOT-CAUSE-2",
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
            "issue": "Checkout Speed - Synthetic Test",
            "possible_root_cause": (
                "The payment step may have a timeout or rendering issue."
            ),
            "supporting_feedback_ids": [101, 102],
            "supporting_evidence": [
                "Checkout times out before payment completes.",
                "The payment page freezes during checkout.",
            ],
            "confidence": "Medium",
            "evidence_gaps": ["Server logs are unavailable."],
            "recommended_investigation": [
                "Review payment-step latency and browser logs."
            ],
        }

        app = AppTest.from_file(
            str(Path(__file__).resolve().parents[1] / "app.py")
        )
        app.session_state["feedback_history"] = records
        app.session_state["product_updates"] = []

        with (
            patch("analyzer.analyze_root_cause", return_value=response),
            patch("memory.search_feedback", return_value=[]),
        ):
            app.run(timeout=15)
            app.switch_page(
                "app_pages/root_cause_detective.py"
            ).run(timeout=15)
            app.button[0].click().run()

        assert not app.exception, app.exception
        assert any(
            "Possible root-cause hypothesis" in item.value
            for item in app.subheader
        )
        assert any(
            "Feedback #101" in item.label
            for item in app.expander
        )
        assert any(
            "Feedback #102" in item.label
            for item in app.expander
        )

    def test_empty_database_shows_empty_state(self):
        app = AppTest.from_file(
            str(Path(__file__).resolve().parents[1] / "app.py")
        )
        app.session_state["feedback_history"] = []
        app.session_state["product_updates"] = []
        app.run(timeout=15)
        app.switch_page("app_pages/root_cause_detective.py").run(timeout=15)

        assert not app.exception, app.exception
        assert any(
            "Add feedback before running" in item.value
            for item in app.info
        )


if __name__ == "__main__":
    unittest.main()
