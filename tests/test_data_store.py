import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from data_store import FeedbackStore, product_update_key


class FeedbackStoreTests(unittest.TestCase):
    def test_feedback_and_updates_persist_across_store_instances(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "pulseloop.db"
            feedback = {
                "date": "2026-12-15T10:00:00",
                "source": "Support",
                "feedback": "The dashboard is slow.",
                "customer_id": "customer-1",
                "sentiment": "Negative",
                "category": "Performance",
                "theme": "Dashboard speed",
                "summary": "Dashboard performance is slow.",
                "urgency": "High",
                "action": "Profile dashboard loading.",
                "created_at": "2026-12-15T10:00:00",
            }
            update = {
                "date": "2026-12-16",
                "update": "Optimized dashboard loading.",
                "theme": "Dashboard speed",
                "created_at": "2026-12-16T09:00:00",
            }

            first_store = FeedbackStore(database_path)
            first_store.save_feedback(feedback)
            first_store.save_product_update(update)

            reopened_store = FeedbackStore(database_path)
            self.assertEqual(
                reopened_store.load_feedback(),
                [{**feedback, "id": 1}],
            )
            self.assertEqual(
                reopened_store.load_product_updates(),
                [{**update, "id": 1}],
            )

    def test_explicit_customer_associations_save_load_edit_and_delete(self):
        with tempfile.TemporaryDirectory() as directory:
            directory_path = Path(directory)
            database_path = directory_path / "pulseloop.db"
            update = {
                "date": "2026-12-16",
                "update": "Improved checkout.",
                "theme": "Checkout Speed",
                "created_at": "2026-12-16T09:00:00",
            }

            store = FeedbackStore(database_path)
            store.save_product_update(update)
            store.save_product_update_customer_ids(
                update,
                ["customer-2", "customer-1", "customer-1"],
            )

            reopened_store = FeedbackStore(database_path)
            associations = reopened_store.load_product_update_customer_ids()

            self.assertEqual(
                associations,
                {
                    str(update["id"]): [
                        "customer-1",
                        "customer-2",
                    ]
                },
            )

            reopened_store.save_product_update_customer_ids(
                update,
                ["customer-3"],
            )
            self.assertEqual(
                reopened_store.load_product_update_customer_ids(),
                {str(update["id"]): ["customer-3"]},
            )

            reopened_store.delete_product_update_customer_ids(update)
            self.assertEqual(
                reopened_store.load_product_update_customer_ids(),
                {},
            )

    def test_database_migration_preserves_records_and_imports_sidecar(self):
        with tempfile.TemporaryDirectory() as directory:
            directory_path = Path(directory)
            database_path = directory_path / "pulseloop.db"
            associations_path = directory_path / "product_update_customers.json"

            with closing(sqlite3.connect(database_path)) as connection:
                connection.executescript(
                    """
                    CREATE TABLE feedback (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        date TEXT NOT NULL,
                        source TEXT NOT NULL,
                        feedback TEXT NOT NULL,
                        customer_id TEXT NOT NULL,
                        sentiment TEXT NOT NULL,
                        category TEXT NOT NULL,
                        theme TEXT NOT NULL,
                        summary TEXT NOT NULL,
                        urgency TEXT NOT NULL,
                        action TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE product_updates (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        date TEXT NOT NULL,
                        update_description TEXT NOT NULL,
                        theme TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    INSERT INTO product_updates (
                        date, update_description, theme, created_at
                    ) VALUES (
                        '2026-12-16',
                        'Improved checkout.',
                        'Checkout Speed',
                        '2026-12-16T09:00:00'
                    );
                    """
                )

            update = {
                "date": "2026-12-16",
                "update": "Improved checkout.",
                "theme": "Checkout Speed",
                "created_at": "2026-12-16T09:00:00",
            }
            associations_path.write_text(
                json.dumps(
                    {
                        product_update_key(update): [
                            "customer-1",
                            "customer-2",
                        ]
                    }
                ),
                encoding="utf-8",
            )

            store = FeedbackStore(database_path, associations_path)
            reopened_store = FeedbackStore(database_path, associations_path)
            stored_updates = store.load_product_updates()
            associations = store.load_product_update_customer_ids()

            self.assertEqual(len(stored_updates), 1)
            self.assertEqual(stored_updates[0]["update"], update["update"])
            self.assertEqual(
                associations,
                {"1": ["customer-1", "customer-2"]},
            )
            self.assertEqual(
                reopened_store.load_product_update_customer_ids(),
                associations,
            )

    def test_decision_tables_migrate_without_modifying_existing_records(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "pulseloop.db"
            store = FeedbackStore(database_path)

            with closing(sqlite3.connect(database_path)) as connection:
                connection.execute("PRAGMA foreign_keys = ON")
                tables = {
                    row[0]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                }
                feedback_count = connection.execute(
                    "SELECT COUNT(*) FROM feedback"
                ).fetchone()[0]
                update_count = connection.execute(
                    "SELECT COUNT(*) FROM product_updates"
                ).fetchone()[0]

            self.assertIn("product_decisions", tables)
            self.assertIn("decision_feedback_links", tables)
            self.assertIn("decision_product_update_links", tables)
            self.assertEqual(feedback_count, 0)
            self.assertEqual(update_count, 0)
            self.assertEqual(store.load_decisions(), [])

    def test_decision_create_read_edit_delete_and_link_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "pulseloop.db"
            store = FeedbackStore(database_path)
            feedback = {
                "date": "2026-01-01T09:00:00",
                "source": "Support",
                "feedback": "Checkout fails.",
                "customer_id": "customer-1",
                "sentiment": "Negative",
                "category": "Bug",
                "theme": "Checkout Speed",
                "summary": "Checkout failure.",
                "urgency": "High",
                "action": "Investigate.",
                "created_at": "2026-01-01T09:00:00",
            }
            update = {
                "date": "2026-01-02",
                "update": "Improved checkout.",
                "theme": "Checkout Speed",
                "created_at": "2026-01-02T09:00:00",
            }
            feedback_id = store.save_feedback(feedback)
            store.save_product_update(update)
            update_id = update["id"]
            decision = {
                "title": "Improve checkout reliability",
                "description": "Address checkout failures.",
                "rationale": "Repeated customer reports.",
                "decision_date": "2026-01-03",
                "status": "Approved",
                "outcome_notes": "",
                "created_at": "2026-01-03T09:00:00",
                "updated_at": "2026-01-03T09:00:00",
            }

            decision_id = store.save_decision(
                decision,
                [feedback_id],
                [update_id],
            )
            saved = store.load_decisions()[0]
            self.assertEqual(saved["id"], decision_id)
            self.assertEqual(saved["feedback_ids"], [feedback_id])
            self.assertEqual(saved["product_update_ids"], [update_id])

            edited = {
                **decision,
                "title": "Harden payment reliability",
                "status": "In Progress",
                "outcome_notes": "Monitoring.",
                "updated_at": "2026-01-04T09:00:00",
            }
            store.update_decision(
                decision_id,
                edited,
                [feedback_id],
                [update_id],
            )
            reloaded = store.load_decisions()[0]
            self.assertEqual(reloaded["title"], "Harden payment reliability")
            self.assertEqual(reloaded["status"], "In Progress")

            store.delete_decision(decision_id)
            self.assertEqual(store.load_decisions(), [])
            self.assertEqual(len(store.load_feedback()), 1)
            self.assertEqual(len(store.load_product_updates()), 1)

    def test_invalid_references_and_duplicate_links_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            store = FeedbackStore(Path(directory) / "pulseloop.db")
            decision = {
                "title": "Test decision",
                "description": "Test description.",
                "rationale": "Test rationale.",
                "decision_date": "2026-01-03",
                "status": "Proposed",
                "outcome_notes": "",
                "created_at": "2026-01-03T09:00:00",
                "updated_at": "2026-01-03T09:00:00",
            }

            with self.assertRaisesRegex(ValueError, "Feedback ID 999"):
                store.save_decision(decision, [999], [])
            with self.assertRaisesRegex(ValueError, "Product update ID 999"):
                store.save_decision(decision, [], [999])
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                store.save_decision(decision, [1, 1], [])

    def test_foreign_key_restriction_blocks_link_to_missing_record(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "pulseloop.db"
            store = FeedbackStore(database_path)
            with closing(sqlite3.connect(database_path)) as connection:
                connection.execute("PRAGMA foreign_keys = ON")
                with self.assertRaises(sqlite3.IntegrityError):
                    connection.execute(
                        """
                        INSERT INTO decision_feedback_links (
                            decision_id, feedback_id, created_at
                        )
                        VALUES (?, ?, ?)
                        """,
                        (999, 999, "test"),
                    )


if __name__ == "__main__":
    unittest.main()
