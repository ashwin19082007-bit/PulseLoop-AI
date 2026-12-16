import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class WhatIfUiTests(unittest.TestCase):
    def test_slider_updates_hypothetical_metrics(self):
        records = [
            {
                "date": "2026-01-01T09:00:00",
                "source": "Synthetic Test",
                "feedback": "[SYNTHETIC TEST] Checkout fails.",
                "customer_id": "SYNTHETIC-WHAT-IF-UI-1",
                "sentiment": "Negative",
                "category": "Performance",
                "theme": "Checkout Speed - Synthetic Test",
                "summary": "[SYNTHETIC TEST] Checkout failure.",
                "urgency": "High",
                "action": "Synthetic test only.",
                "created_at": "2026-01-01T09:00:00",
                "is_synthetic": True,
            },
            {
                "date": "2026-01-02T09:00:00",
                "source": "Synthetic Test",
                "feedback": "[SYNTHETIC TEST] Checkout freezes.",
                "customer_id": "SYNTHETIC-WHAT-IF-UI-2",
                "sentiment": "Negative",
                "category": "Performance",
                "theme": "Checkout Speed - Synthetic Test",
                "summary": "[SYNTHETIC TEST] Checkout freeze.",
                "urgency": "Medium",
                "action": "Synthetic test only.",
                "created_at": "2026-01-02T09:00:00",
                "is_synthetic": True,
            },
        ]

        app = AppTest.from_file(
            str(Path(__file__).resolve().parents[1] / "app.py")
        )
        app.session_state["feedback_history"] = records
        app.session_state["product_updates"] = []
        app.run(timeout=15)
        app.switch_page("app_pages/intelligence_lab.py").run(timeout=15)

        assert not app.exception, app.exception
        slider = app.slider(key="intelligence_lab_reduction")
        slider.set_value(25).run()
        assert not app.exception, app.exception
        assert [metric.value for metric in app.metric[:3]] == ["0.5", "0.5", "0.2"]

        slider = app.slider(key="intelligence_lab_reduction")
        slider.set_value(100).run()
        assert not app.exception, app.exception
        assert [metric.value for metric in app.metric[:3]] == ["2.0", "2.0", "1.0"]

        assert any(
            "hypothetical estimates" in warning.value
            for warning in app.warning
        )


if __name__ == "__main__":
    unittest.main()
