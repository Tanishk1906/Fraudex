
import sqlite3

from transaction_store import DATABASE_PATH


def main():
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        # Select an account that has outgoing transactions.
        account = connection.execute(
            """
            SELECT sender_id
            FROM transactions
            LIMIT 1
            """
        ).fetchone()[0]

        print(f"Test account: {account}")

        queries = {
            "Outgoing transactions": """
                SELECT transaction_id, step, amount, receiver_id
                FROM transactions
                WHERE sender_id = ?
                ORDER BY step, transaction_id
                LIMIT 10
            """,
            "Incoming transactions": """
                SELECT transaction_id, step, amount, sender_id
                FROM transactions
                WHERE receiver_id = ?
                ORDER BY step, transaction_id
                LIMIT 10
            """,
        }

        for name, query in queries.items():
            print(f"\n========== {name} ==========")

            plan = connection.execute(
                "EXPLAIN QUERY PLAN " + query,
                (account,),
            ).fetchall()

            for row in plan:
                print("Query plan:", row[3])

            results = connection.execute(
                query, (account,)
            ).fetchall()

            print(f"Records returned: {len(results)}")

            for record in results[:3]:
                print(record)

    finally:
        connection.close()


if __name__ == "__main__":
    main()
