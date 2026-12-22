from collections import defaultdict
from typing import Any

from app.database.transaction_store import get_connection


def get_dashboard_analytics() -> dict[str, Any]:
    """
    Generate dashboard analytics from the transaction database.

    Fraud labels are intentionally excluded because they are
    not stored in the investigation database.
    """

    query = """
        SELECT
            step,
            transaction_type,
            COUNT(*) AS transaction_count,
            SUM(amount) AS total_amount
        FROM transactions
        GROUP BY step, transaction_type
        ORDER BY step, transaction_type
    """

    with get_connection() as connection:
        rows = connection.execute(query).fetchall()

    total_transactions = 0
    total_amount = 0.0

    transaction_types = defaultdict(
        lambda: {
            "transaction_count": 0,
            "total_amount": 0.0,
        }
    )

    step_data = defaultdict(
        lambda: {
            "transactions": 0,
            "total_amount": 0.0,
        }
    )

    for row in rows:
        step = row["step"]
        transaction_type = row["transaction_type"]
        count = row["transaction_count"]
        amount = row["total_amount"] or 0.0

        total_transactions += count
        total_amount += amount

        transaction_types[transaction_type][
            "transaction_count"
        ] += count

        transaction_types[transaction_type][
            "total_amount"
        ] += amount

        step_data[step]["transactions"] += count
        step_data[step]["total_amount"] += amount

    type_breakdown = [
        {
            "transaction_type": transaction_type,
            "transaction_count": values["transaction_count"],
            "total_amount": round(values["total_amount"], 2),
        }
        for transaction_type, values in sorted(
            transaction_types.items()
        )
    ]

    transaction_trend = [
        {
            "step": step,
            "transactions": values["transactions"],
            "total_amount": round(values["total_amount"], 2),
        }
        for step, values in sorted(step_data.items())
    ]

    return {
        "total_transactions": total_transactions,
        "total_amount": round(total_amount, 2),
        "average_transaction_amount": (
            round(total_amount / total_transactions, 2)
            if total_transactions
            else 0.0
        ),
        "total_steps": len(step_data),
        "transaction_types": type_breakdown,
        "transaction_trend": transaction_trend,
    }