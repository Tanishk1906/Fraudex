import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATABASE_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "database"
    / "transactions.sqlite"
)


def get_account_summary(account_id: str) -> dict[str, Any] | None:
    """
    Return an account's transaction activity summary.
    Fraud labels are deliberately excluded.
    """
    query = """
        SELECT
            COUNT(*) AS total_transactions,
            SUM(CASE WHEN sender_id = ? THEN 1 ELSE 0 END)
                AS outgoing_count,
            SUM(CASE WHEN receiver_id = ? THEN 1 ELSE 0 END)
                AS incoming_count,
            SUM(CASE WHEN sender_id = ? THEN amount ELSE 0 END)
                AS outgoing_amount,
            SUM(CASE WHEN receiver_id = ? THEN amount ELSE 0 END)
                AS incoming_amount,
            MIN(step) AS first_active_step,
            MAX(step) AS last_active_step
        FROM transactions
        WHERE sender_id = ? OR receiver_id = ?
    """

    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            query,
            (
                account_id,
                account_id,
                account_id,
                account_id,
                account_id,
                account_id,
            ),
        ).fetchone()

    if row["total_transactions"] == 0:
        return None

    return dict(row)


def get_account_transactions(
    account_id: str,
    direction: str,
    limit: int = 50,
    offset: int = 0,
    transaction_type: str | None = None,
    start_step: int | None = None,
    end_step: int | None = None,
) -> list[dict[str, Any]]:
    """
    Retrieve paginated transactions with optional filters.
    """

    if direction == "outgoing":
        account_column = "sender_id"
        counterparty_column = "receiver_id"
    elif direction == "incoming":
        account_column = "receiver_id"
        counterparty_column = "sender_id"
    else:
        raise ValueError("Direction must be 'incoming' or 'outgoing'.")

    if start_step is not None and end_step is not None:
        if start_step > end_step:
            raise ValueError("start_step cannot exceed end_step.")

    limit = max(1, min(limit, 100))
    offset = max(0, offset)

    conditions = [f"{account_column} = ?"]
    parameters: list[Any] = [account_id]

    if transaction_type is not None:
        conditions.append("transaction_type = ?")
        parameters.append(transaction_type)

    if start_step is not None:
        conditions.append("step >= ?")
        parameters.append(start_step)

    if end_step is not None:
        conditions.append("step <= ?")
        parameters.append(end_step)

    parameters.extend([limit, offset])

    query = f"""
        SELECT
            transaction_id,
            step,
            transaction_type,
            amount,
            {counterparty_column} AS counterparty_id,
            old_balance_org,
            new_balance_orig,
            old_balance_dest,
            new_balance_dest
        FROM transactions
        WHERE {" AND ".join(conditions)}
        ORDER BY step, transaction_id
        LIMIT ? OFFSET ?
    """

    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            query,
            parameters,
        ).fetchall()

    return [dict(row) for row in rows]


def get_connected_accounts(
    account_id: str,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """
    Retrieve accounts that have directly transacted with this account.
    """

    limit = max(1, min(limit, 100))

    query = """
        SELECT
            counterparty_id,
            COUNT(*) AS transaction_count,
            SUM(amount) AS total_amount,
            MIN(step) AS first_active_step,
            MAX(step) AS last_active_step
        FROM (
            SELECT
                receiver_id AS counterparty_id,
                amount,
                step
            FROM transactions
            WHERE sender_id = ?

            UNION ALL

            SELECT
                sender_id AS counterparty_id,
                amount,
                step
            FROM transactions
            WHERE receiver_id = ?
        )
        GROUP BY counterparty_id
        ORDER BY transaction_count DESC
        LIMIT ?
    """

    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            query,
            (account_id, account_id, limit),
        ).fetchall()

    return [dict(row) for row in rows]