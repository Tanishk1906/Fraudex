
import sqlite3
from typing import Any
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATABASE_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "database"
    / "transactions.sqlite"
)


def trace_two_hop_relationships(
    source_account: str,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """
    Find chronological two-hop transaction paths:

    Source account -> Bridge account -> Destination account

    Only customer accounts are included.
    The second transaction must occur at a strictly later step.
    Fraud labels are never queried.
    """

    limit = max(1, min(limit, 100))

    query = """
        SELECT
            first.transaction_id AS first_transaction_id,
            first.sender_id AS source_account,
            first.receiver_id AS bridge_account,
            first.step AS first_step,
            first.transaction_type AS first_transaction_type,
            first.amount AS first_amount,

            second.transaction_id AS second_transaction_id,
            second.receiver_id AS destination_account,
            second.step AS second_step,
            second.transaction_type AS second_transaction_type,
            second.amount AS second_amount

        FROM transactions AS first

        INNER JOIN transactions AS second
            ON second.sender_id = first.receiver_id
            AND second.step > first.step

        WHERE first.sender_id = ?
            AND first.receiver_id LIKE 'C%'
            AND second.receiver_id LIKE 'C%'
            AND first.sender_id LIKE 'C%'
            AND first.receiver_id != first.sender_id
            AND second.receiver_id != second.sender_id

        ORDER BY
            first.step,
            first.transaction_id,
            second.step,
            second.transaction_id

        LIMIT ?
    """

    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.row_factory = sqlite3.Row

        rows = connection.execute(
            query,
            (source_account, limit),
        ).fetchall()

    return [dict(row) for row in rows]
