import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any


DEFAULT_DATABASE_PATH = Path(__file__).resolve().parent / "data" / "pulseloop.db"
CUSTOMER_ASSOCIATIONS_PATH = (
    Path(__file__).resolve().parent / "data" / "product_update_customers.json"
)


class FeedbackStore:
    def __init__(
        self,
        database_path: Path | str = DEFAULT_DATABASE_PATH,
        customer_associations_path: Path | str = CUSTOMER_ASSOCIATIONS_PATH,
    ):
        self.database_path = Path(database_path)
        self.customer_associations_path = Path(customer_associations_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.customer_associations_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_database()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize_database(self) -> None:
        with closing(self._connect()) as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS feedback (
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

                CREATE TABLE IF NOT EXISTS product_updates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    update_description TEXT NOT NULL,
                    theme TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS product_update_customer_associations (
                    product_update_id INTEGER NOT NULL,
                    customer_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (product_update_id, customer_id),
                    FOREIGN KEY (product_update_id)
                        REFERENCES product_updates(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS
                    idx_product_update_customer_associations_customer_id
                    ON product_update_customer_associations(customer_id);

                CREATE TABLE IF NOT EXISTS product_decisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    rationale TEXT NOT NULL,
                    decision_date TEXT NOT NULL,
                    status TEXT NOT NULL,
                    outcome_notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS decision_feedback_links (
                    decision_id INTEGER NOT NULL,
                    feedback_id INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (decision_id, feedback_id),
                    FOREIGN KEY (decision_id)
                        REFERENCES product_decisions(id) ON DELETE CASCADE,
                    FOREIGN KEY (feedback_id)
                        REFERENCES feedback(id) ON DELETE RESTRICT
                );

                CREATE TABLE IF NOT EXISTS decision_product_update_links (
                    decision_id INTEGER NOT NULL,
                    product_update_id INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (decision_id, product_update_id),
                    FOREIGN KEY (decision_id)
                        REFERENCES product_decisions(id) ON DELETE CASCADE,
                    FOREIGN KEY (product_update_id)
                        REFERENCES product_updates(id) ON DELETE RESTRICT
                );

                CREATE INDEX IF NOT EXISTS
                    idx_product_decisions_decision_date
                    ON product_decisions(decision_date);

                CREATE INDEX IF NOT EXISTS
                    idx_product_decisions_status
                    ON product_decisions(status);

                CREATE INDEX IF NOT EXISTS
                    idx_decision_feedback_links_feedback_id
                    ON decision_feedback_links(feedback_id);

                CREATE INDEX IF NOT EXISTS
                    idx_decision_product_update_links_product_update_id
                    ON decision_product_update_links(product_update_id);
                """
            )
            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(product_updates)"
                ).fetchall()
            }
            if "update" in columns and "update_description" not in columns:
                connection.execute(
                    'ALTER TABLE product_updates RENAME COLUMN "update" '
                    "TO update_description"
                )
            self._migrate_sidecar_associations(connection)
            connection.commit()

    def _migrate_sidecar_associations(
        self,
        connection: sqlite3.Connection,
    ) -> None:
        if not self.customer_associations_path.exists():
            return

        try:
            associations = json.loads(
                self.customer_associations_path.read_text(encoding="utf-8")
            )
        except (json.JSONDecodeError, OSError) as error:
            raise ValueError(
                "Product update customer associations could not be read."
            ) from error

        if not isinstance(associations, dict):
            raise ValueError(
                "Product update customer associations have an invalid format."
            )

        updates = connection.execute(
            """
            SELECT id, date, update_description, theme, created_at
            FROM product_updates
            """
        ).fetchall()
        update_by_key = {
            product_update_key(
                {
                    "date": update["date"],
                    "update": update["update_description"],
                    "theme": update["theme"],
                    "created_at": update["created_at"],
                }
            ): update["id"]
            for update in updates
        }

        for key, customer_ids in associations.items():
            update_id = update_by_key.get(str(key))
            if update_id is None or not isinstance(customer_ids, list):
                continue
            for customer_id in customer_ids:
                normalized_id = str(customer_id).strip()
                if normalized_id:
                    connection.execute(
                        """
                        INSERT OR IGNORE INTO
                            product_update_customer_associations (
                                product_update_id, customer_id, created_at
                            )
                        VALUES (?, ?, ?)
                        """,
                        (update_id, normalized_id, "migration"),
                    )

    def save_feedback(self, record: dict[str, Any]) -> int:
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute(
                """
                INSERT INTO feedback (
                    date, source, feedback, customer_id, sentiment, category,
                    theme, summary, urgency, action, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["date"],
                    record["source"],
                    record["feedback"],
                    record["customer_id"],
                    record["sentiment"],
                    record["category"],
                    record["theme"],
                    record["summary"],
                    record["urgency"],
                    record["action"],
                    record["created_at"],
                ),
            )
            return int(cursor.lastrowid)

    def load_feedback(self) -> list[dict[str, Any]]:
        with closing(self._connect()) as connection:
            rows = connection.execute(
                """
                SELECT id, date, source, feedback, customer_id, sentiment, category,
                       theme, summary, urgency, action, created_at
                FROM feedback
                ORDER BY date ASC, id ASC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def save_product_update(self, update: dict[str, Any]) -> int:
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute(
                """
                INSERT INTO product_updates (
                    date, update_description, theme, created_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    update["date"],
                    update["update"],
                    update["theme"],
                    update["created_at"],
                ),
            )
            update_id = int(cursor.lastrowid)
            update["id"] = update_id
            return update_id

    def load_product_updates(self) -> list[dict[str, Any]]:
        with closing(self._connect()) as connection:
            rows = connection.execute(
                """
                SELECT id, date, update_description AS "update", theme, created_at
                FROM product_updates
                ORDER BY date DESC, id DESC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def save_product_update_customer_ids(
        self,
        update: dict[str, Any],
        customer_ids: list[str],
    ) -> None:
        normalized_ids = sorted(
            {
                customer_id.strip()
                for customer_id in customer_ids
                if customer_id.strip()
            }
        )
        update_id = self._resolve_product_update_id(update)
        with closing(self._connect()) as connection, connection:
            connection.execute(
                """
                DELETE FROM product_update_customer_associations
                WHERE product_update_id = ?
                """,
                (update_id,),
            )
            connection.executemany(
                """
                INSERT INTO product_update_customer_associations (
                    product_update_id, customer_id, created_at
                )
                VALUES (?, ?, ?)
                """,
                [
                    (update_id, customer_id, "user")
                    for customer_id in normalized_ids
                ],
            )

    def delete_product_update_customer_ids(
        self,
        update: dict[str, Any],
    ) -> None:
        self.save_product_update_customer_ids(update, [])

    def _resolve_product_update_id(self, update: dict[str, Any]) -> int:
        if update.get("id") is not None:
            return int(update["id"])

        with closing(self._connect()) as connection:
            row = connection.execute(
                """
                SELECT id
                FROM product_updates
                WHERE date = ?
                  AND update_description = ?
                  AND theme = ?
                  AND created_at = ?
                LIMIT 1
                """,
                (
                    update.get("date"),
                    update.get("update"),
                    update.get("theme"),
                    update.get("created_at"),
                ),
            ).fetchone()
        if row is None:
            raise ValueError("Product update could not be found.")
        return int(row["id"])

    def load_product_update_customer_ids(self) -> dict[str, list[str]]:
        with closing(self._connect()) as connection:
            rows = connection.execute(
                """
                SELECT product_update_id, customer_id
                FROM product_update_customer_associations
                ORDER BY product_update_id, customer_id
                """
            ).fetchall()

        associations: dict[str, list[str]] = {}
        for row in rows:
            associations.setdefault(str(row["product_update_id"]), []).append(
                row["customer_id"]
            )
        return associations

    def save_decision(
        self,
        decision: dict[str, Any],
        feedback_ids: list[int],
        product_update_ids: list[int],
    ) -> int:
        normalized_feedback_ids = _normalize_integer_ids(feedback_ids)
        normalized_update_ids = _normalize_integer_ids(product_update_ids)
        with closing(self._connect()) as connection:
            connection.execute("PRAGMA foreign_keys = ON")
            with connection:
                self._validate_decision_reference_ids(
                    connection,
                    normalized_feedback_ids,
                    normalized_update_ids,
                )
                cursor = connection.execute(
                    """
                    INSERT INTO product_decisions (
                        title, description, rationale, decision_date, status,
                        outcome_notes, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        decision["title"],
                        decision["description"],
                        decision["rationale"],
                        decision["decision_date"],
                        decision["status"],
                        decision.get("outcome_notes", ""),
                        decision["created_at"],
                        decision["updated_at"],
                    ),
                )
                decision_id = int(cursor.lastrowid)
                self._replace_decision_links(
                    connection,
                    decision_id,
                    normalized_feedback_ids,
                    normalized_update_ids,
                )
                return decision_id

    def update_decision(
        self,
        decision_id: int,
        decision: dict[str, Any],
        feedback_ids: list[int],
        product_update_ids: list[int],
    ) -> None:
        normalized_feedback_ids = _normalize_integer_ids(feedback_ids)
        normalized_update_ids = _normalize_integer_ids(product_update_ids)
        with closing(self._connect()) as connection:
            connection.execute("PRAGMA foreign_keys = ON")
            with connection:
                existing = connection.execute(
                    "SELECT id FROM product_decisions WHERE id = ?",
                    (decision_id,),
                ).fetchone()
                if existing is None:
                    raise ValueError("Decision could not be found.")

                self._validate_decision_reference_ids(
                    connection,
                    normalized_feedback_ids,
                    normalized_update_ids,
                )
                connection.execute(
                    """
                    UPDATE product_decisions
                    SET title = ?, description = ?, rationale = ?,
                        decision_date = ?, status = ?, outcome_notes = ?,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        decision["title"],
                        decision["description"],
                        decision["rationale"],
                        decision["decision_date"],
                        decision["status"],
                        decision.get("outcome_notes", ""),
                        decision["updated_at"],
                        decision_id,
                    ),
                )
                self._replace_decision_links(
                    connection,
                    decision_id,
                    normalized_feedback_ids,
                    normalized_update_ids,
                )

    def delete_decision(self, decision_id: int) -> None:
        with closing(self._connect()) as connection:
            connection.execute("PRAGMA foreign_keys = ON")
            with connection:
                cursor = connection.execute(
                    "DELETE FROM product_decisions WHERE id = ?",
                    (decision_id,),
                )
                if cursor.rowcount == 0:
                    raise ValueError("Decision could not be found.")

    def load_decisions(self) -> list[dict[str, Any]]:
        with closing(self._connect()) as connection:
            connection.execute("PRAGMA foreign_keys = ON")
            decisions = connection.execute(
                """
                SELECT id, title, description, rationale, decision_date, status,
                       outcome_notes, created_at, updated_at
                FROM product_decisions
                ORDER BY decision_date DESC, id DESC
                """
            ).fetchall()

            results = []
            for decision in decisions:
                decision_record = dict(decision)
                decision_record["feedback_ids"] = [
                    row["feedback_id"]
                    for row in connection.execute(
                        """
                        SELECT feedback_id
                        FROM decision_feedback_links
                        WHERE decision_id = ?
                        ORDER BY feedback_id
                        """,
                        (decision["id"],),
                    ).fetchall()
                ]
                decision_record["product_update_ids"] = [
                    row["product_update_id"]
                    for row in connection.execute(
                        """
                        SELECT product_update_id
                        FROM decision_product_update_links
                        WHERE decision_id = ?
                        ORDER BY product_update_id
                        """,
                        (decision["id"],),
                    ).fetchall()
                ]
                results.append(decision_record)
            return results

    def _validate_decision_reference_ids(
        self,
        connection: sqlite3.Connection,
        feedback_ids: list[int],
        product_update_ids: list[int],
    ) -> None:
        for feedback_id in feedback_ids:
            row = connection.execute(
                "SELECT id FROM feedback WHERE id = ?",
                (feedback_id,),
            ).fetchone()
            if row is None:
                raise ValueError(
                    f"Feedback ID {feedback_id} does not exist."
                )

        for product_update_id in product_update_ids:
            row = connection.execute(
                "SELECT id FROM product_updates WHERE id = ?",
                (product_update_id,),
            ).fetchone()
            if row is None:
                raise ValueError(
                    f"Product update ID {product_update_id} does not exist."
                )

    def _replace_decision_links(
        self,
        connection: sqlite3.Connection,
        decision_id: int,
        feedback_ids: list[int],
        product_update_ids: list[int],
    ) -> None:
        connection.execute(
            "DELETE FROM decision_feedback_links WHERE decision_id = ?",
            (decision_id,),
        )
        connection.execute(
            "DELETE FROM decision_product_update_links WHERE decision_id = ?",
            (decision_id,),
        )
        connection.executemany(
            """
            INSERT INTO decision_feedback_links (
                decision_id, feedback_id, created_at
            )
            VALUES (?, ?, ?)
            """,
            [
                (decision_id, feedback_id, "user")
                for feedback_id in feedback_ids
            ],
        )
        connection.executemany(
            """
            INSERT INTO decision_product_update_links (
                decision_id, product_update_id, created_at
            )
            VALUES (?, ?, ?)
            """,
            [
                (decision_id, product_update_id, "user")
                for product_update_id in product_update_ids
            ],
        )


def _normalize_integer_ids(ids: list[int]) -> list[int]:
    normalized = []
    for value in ids:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("Referenced IDs must be integers.")
        normalized.append(value)
    if len(set(normalized)) != len(normalized):
        raise ValueError("Duplicate referenced IDs are not allowed.")
    return sorted(normalized)


def product_update_key(update: dict[str, Any]) -> str:
    identity = "|".join(
        [
            str(update.get("date", "")),
            str(update.get("update", "")),
            str(update.get("theme", "")),
            str(update.get("created_at", "")),
        ]
    )
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()
