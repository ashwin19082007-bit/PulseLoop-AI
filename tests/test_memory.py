import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from memory import analyze_feedback_history, search_feedback, store_decision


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
            get_client.return_value.arecall = AsyncMock(return_value=response)
            get_client.return_value.aclose = AsyncMock()
            results = search_feedback("checkout")

        self.assertEqual(results[0]["text"], "Extracted semantic summary.")
        self.assertEqual(
            results[0]["chunk_text"],
            ["Original raw chunk text.", "Second raw chunk text."],
        )
        get_client.return_value.arecall.assert_awaited_once_with(
            bank_id="pulseloop-feedback",
            query="checkout",
            budget="mid",
            include_chunks=True,
        )
        get_client.return_value.aclose.assert_awaited_once()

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
            get_client.return_value.arecall = AsyncMock(return_value=response)
            get_client.return_value.aclose = AsyncMock()
            results = search_feedback("checkout")

        self.assertEqual(results[0]["text"], "Extracted semantic summary.")
        self.assertEqual(results[0]["chunk_text"], [])

    def test_returns_empty_list_for_empty_recall_results(self):
        response = SimpleNamespace(results=[], chunks=None)

        with patch("memory.get_hindsight_client") as get_client:
            get_client.return_value.arecall = AsyncMock(return_value=response)
            get_client.return_value.aclose = AsyncMock()
            results = search_feedback("missing")

        self.assertEqual(results, [])

    def test_reflection_runs_inside_an_active_event_loop(self):
        response = SimpleNamespace(text="Hindsight reflection.")

        async def invoke_from_running_loop():
            with patch("memory.get_hindsight_client") as get_client:
                get_client.return_value.areflect = AsyncMock(
                    return_value=response
                )
                get_client.return_value.aclose = AsyncMock()

                answer = analyze_feedback_history("recurring complaints")

                self.assertEqual(answer, "Hindsight reflection.")
                get_client.return_value.areflect.assert_awaited_once_with(
                    bank_id="pulseloop-feedback",
                    query="recurring complaints",
                    budget="mid",
                )
                get_client.return_value.aclose.assert_awaited_once()

        asyncio.run(invoke_from_running_loop())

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
