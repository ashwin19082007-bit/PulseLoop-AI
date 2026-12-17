import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class DecisionMemoryUiTests(unittest.TestCase):
    def test_decision_memory_page_loads_and_empty_state_is_clear(self):
        empty_store = SimpleNamespace(
            load_feedback=lambda: [],
            load_product_updates=lambda: [],
            load_decisions=lambda: [],
        )

        app = AppTest.from_file(
            str(Path(__file__).resolve().parents[1] / "app.py")
        )
        app.session_state["feedback_history"] = []
        app.session_state["product_updates"] = []

        with patch("data_store.FeedbackStore", return_value=empty_store):
            app.run(timeout=15)
            app.switch_page("app_pages/decision_memory.py").run(timeout=15)

        assert not app.exception, app.exception
        assert any(
            "No decisions have been recorded yet" in item.value
            for item in app.info
        )

    def test_decision_memory_navigation_remains_available(self):
        app = AppTest.from_file(
            str(Path(__file__).resolve().parents[1] / "app.py")
        )
        app.run(timeout=15)
        app.switch_page("app_pages/decision_memory.py").run(timeout=15)

        assert not app.exception, app.exception
        assert any(
            "Decision Memory" in item.value
            for item in app.title
        )


if __name__ == "__main__":
    unittest.main()
