
import sqlite3
from pathlib import Path

import pandas as pd


DB_PATH = Path("data/processed/graph/direct_relationship_history.sqlite")
TEST_PATH = Path(
    "data/processed/graph/historical_graph_features_steps_379_743.csv.gz"
)

CHUNK_SIZE = 100_000

conn = sqlite3.connect(DB_PATH)

# Confirm the database contains history through validation.
stored_pairs = conn.execute(
    "SELECT COUNT(*) FROM relationships"
).fetchone()[0]

print("Existing training + validation pairs:", stored_pairs)

repeated_directed = 0
repeated_unordered = 0
test_customer_transactions = 0
test_unique_pairs = set()

cursor = conn.cursor()

for chunk_number, chunk in enumerate(
    pd.read_csv(
        TEST_PATH,
        usecols=["nameOrig", "nameDest"],
        chunksize=CHUNK_SIZE,
    ),
    start=1,
):
    customer = chunk[
        ~chunk["nameOrig"].str.startswith("M")
        & ~chunk["nameDest"].str.startswith("M")
    ]

    test_customer_transactions += len(customer)

    for sender, receiver in customer[
        ["nameOrig", "nameDest"]
    ].itertuples(index=False, name=None):

        if sender <= receiver:
            account_a, account_b = sender, receiver
            direction = "a_to_b"
        else:
            account_a, account_b = receiver, sender
            direction = "b_to_a"

        # Check whether this unordered pair already existed
        # in training or validation, before inserting test activity.
        existing = cursor.execute(
            """
            SELECT a_to_b_count, b_to_a_count
            FROM relationships
            WHERE account_a = ? AND account_b = ?
            """,
            (account_a, account_b),
        ).fetchone()

        if existing is not None:
            repeated_unordered += 1

            if (
                direction == "a_to_b" and existing[0] > 0
            ) or (
                direction == "b_to_a" and existing[1] > 0
            ):
                repeated_directed += 1

        # Track unique test pairs for reporting.
        test_unique_pairs.add((account_a, account_b))

    print(
        f"Processed chunk {chunk_number}: "
        f"{test_customer_transactions:,} customer transactions"
    )

print("\n========== CROSS-WINDOW AUDIT ==========")
print("Test customer-to-customer transactions:", test_customer_transactions)
print("Unique unordered pairs in test:", len(test_unique_pairs))
print("Test transactions repeating a prior unordered pair:", repeated_unordered)
print("Test transactions repeating a prior directed pair:", repeated_directed)

conn.close()
