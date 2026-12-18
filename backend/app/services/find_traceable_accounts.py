
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATABASE_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "database"
    / "transactions.sqlite"
)


def main():
    query = """
        SELECT
            first.sender_id AS source_account,
            first.receiver_id AS bridge_account,
            second.receiver_id AS destination_account,
            first.transaction_id AS first_transaction_id,
            second.transaction_id AS second_transaction_id,
            first.step AS first_step,
            second.step AS second_step
        FROM transactions AS first
        INNER JOIN transactions AS second
            ON second.sender_id = first.receiver_id
            AND second.step > first.step
        WHERE first.sender_id LIKE 'C%'
            AND first.receiver_id LIKE 'C%'
            AND second.receiver_id LIKE 'C%'
            AND first.receiver_id != first.sender_id
            AND second.receiver_id != second.sender_id
        ORDER BY first.transaction_id, second.transaction_id
        LIMIT 10
    """

    with sqlite3.connect(DATABASE_PATH) as connection:
        rows = connection.execute(query).fetchall()

    print(f"Chronological paths found: {len(rows)}")

    for row in rows:
        print("\nSource:", row[0])
        print("Bridge:", row[1])
        print("Destination:", row[2])
        print("First transaction ID:", row[3])
        print("Second transaction ID:", row[4])
        print("First step:", row[5])
        print("Second step:", row[6])


if __name__ == "__main__":
    main()
