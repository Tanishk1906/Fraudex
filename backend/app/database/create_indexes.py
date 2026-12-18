
import sqlite3
import time

from transaction_store import DATABASE_PATH


def main():
    if not DATABASE_PATH.exists():
        raise FileNotFoundError("Transaction database not found.")

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=120,
    )

    start = time.time()

    indexes = [
        (
            "idx_transactions_sender_step",
            """
            CREATE INDEX IF NOT EXISTS idx_transactions_sender_step
            ON transactions(sender_id, step, transaction_id)
            """
        ),
        (
            "idx_transactions_receiver_step",
            """
            CREATE INDEX IF NOT EXISTS idx_transactions_receiver_step
            ON transactions(receiver_id, step, transaction_id)
            """
        ),
        (
            "idx_transactions_step",
            """
            CREATE INDEX IF NOT EXISTS idx_transactions_step
            ON transactions(step, transaction_id)
            """
        ),
    ]

    try:
        for name, query in indexes:
            print(f"Creating index: {name}")
            connection.execute(query)
            connection.commit()
            print(f"Created: {name}")

        print("\nAnalyzing database statistics...")
        connection.execute("ANALYZE")
        connection.commit()

        index_list = connection.execute(
            "PRAGMA index_list('transactions')"
        ).fetchall()

        row_count = connection.execute(
            "SELECT COUNT(*) FROM transactions"
        ).fetchone()[0]

        print("\n========== INDEX SUMMARY ==========")
        print(f"Transaction records: {row_count:,}")
        print(f"Indexes: {len(index_list)}")

        for index in index_list:
            print(f"- {index[1]}")

        print(f"Elapsed: {time.time() - start:.2f} seconds")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
