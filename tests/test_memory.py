import unittest
from types import SimpleNamespace
from unittest.mock import patch

from memory import search_feedback, store_decision


class SearchFeedbackTests(unittest.TestCase):
    def test_preserves_extracted_text_and_raw_chunks(self):
        response = SimpleNamespace(
            results=[
                SimpleNamespace(
                    text="Extracted semantic summary.",
                    type="observation",
                    metadata={"customer_id": "customer-1"},
                    document_id="document-1",
                    occurred_start=None,
                    occurred_end=None,
                )
            ],
            chunks={
                "chunk-1": SimpleNamespace(text="Original raw chunk text."),
                "chunk-2": SimpleNamespace(text="Second raw chunk text."),
            },
        )

        with patch("memory.get_hindsight_client") as get_client:
            get_client.return_value.recall.return_value = response
            results = search_feedback("checkout")

        self.assertEqual(results[0]["text"], "Extracted semantic summary.")
        self.assertEqual(
            results[0]["chunk_text"],
            ["Original raw chunk text.", "Second raw chunk text."],
        )
        get_client.return_value.recall.assert_called_once_with(
            bank_id="pulseloop-feedback",
            query="checkout",
            budget="mid",
            include_chunks=True,
        )

    def test_returns_empty_chunk_text_without_chunks(self):
        response = SimpleNamespace(
            results=[
                SimpleNamespace(
                    text="Extracted semantic summary.",
                    type="world",
                    metadata=None,
                    document_id="document-1",
                    occurred_start=None,
                    occurred_end=None,
                )
            ],
            chunks=None,
        )

        with patch("memory.get_hindsight_client") as get_client:
            get_client.return_value.recall.return_value = response
            results = search_feedback("checkout")

        self.assertEqual(results[0]["text"], "Extracted semantic summary.")
        self.assertEqual(results[0]["chunk_text"], [])

    def test_returns_empty_list_for_empty_recall_results(self):
        response = SimpleNamespace(results=[], chunks=None)

        with patch("memory.get_hindsight_client") as get_client:
            get_client.return_value.recall.return_value = response
            results = search_feedback("missing")

        self.assertEqual(results, [])

    def test_decision_hindsight_failure_does_not_hide_error(self):
        decision = {
            "id": 1,
            "title": "Improve checkout",
            "description": "Improve payment reliability.",
            "rationale": "Repeated feedback.",
            "decision_date": "2026-01-03",
            "status": "Approved",
            "outcome_notes": "",
        }

        with patch("memory.get_hindsight_client") as get_client:
            get_client.return_value.retain.side_effect = RuntimeError(
                "Hindsight unavailable"
            )
            with self.assertRaisesRegex(RuntimeError, "Hindsight unavailable"):
                store_decision(decision, [1], [1])

    def test_decision_hindsight_recovery_succeeds(self):
        decision = {
            "id": 1,
            "title": "Improve checkout",
            "description": "Improve payment reliability.",
            "rationale": "Repeated feedback.",
            "decision_date": "2026-01-03",
            "status": "Approved",
            "outcome_notes": "",
        }

        with patch("memory.get_hindsight_client") as get_client:
            success, message = store_decision(decision, [1], [1])

        self.assertTrue(success)
        self.assertIn("synchronized", message)


if __name__ == "__main__":
    unittest.main()
