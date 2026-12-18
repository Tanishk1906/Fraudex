
import sqlite3
from pathlib import Path

import pandas as pd


INPUT_PATH = Path(
    "data/processed/graph/historical_graph_features_steps_001_323.csv.gz"
)

DB_PATH = Path(
    "data/processed/graph/training_bridge_discovery.sqlite"
)

OUTPUT_PATH = Path(
    "data/processed/graph/training_bridge_candidates_steps_001_323.csv"
)

CHUNK_SIZE = 250_000

DB_PATH.parent.mkdir(parents=True, exist_ok=True)

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Reset the audit table so rerunning this script does not
# accidentally count the same transactions twice.
cursor.execute("DROP TABLE IF EXISTS account_activity")

cursor.execute("""
    CREATE TABLE account_activity (
        account_id TEXT PRIMARY KEY,
        incoming_count INTEGER NOT NULL DEFAULT 0,
        outgoing_count INTEGER NOT NULL DEFAULT 0
    )
""")

conn.commit()

total_customer_transactions = 0

for chunk_number, chunk in enumerate(
    pd.read_csv(
        INPUT_PATH,
        usecols=["nameOrig", "nameDest"],
        chunksize=CHUNK_SIZE,
    ),
    start=1,
):
    # Exclude merchant accounts from both ends.
    customer = chunk[
        ~chunk["nameOrig"].str.startswith("M")
        & ~chunk["nameDest"].str.startswith("M")
    ]

    total_customer_transactions += len(customer)

    incoming_counts = (
        customer.groupby("nameDest")
        .size()
        .to_dict()
    )

    outgoing_counts = (
        customer.groupby("nameOrig")
        .size()
        .to_dict()
    )

    # Add incoming activity.
    cursor.executemany(
        """
        INSERT INTO account_activity (
            account_id, incoming_count
        )
        VALUES (?, ?)
        ON CONFLICT(account_id)
        DO UPDATE SET
            incoming_count =
                incoming_count + excluded.incoming_count
        """,
        incoming_counts.items(),
    )

    # Add outgoing activity.
    cursor.executemany(
        """
        INSERT INTO account_activity (
            account_id, outgoing_count
        )
        VALUES (?, ?)
        ON CONFLICT(account_id)
        DO UPDATE SET
            outgoing_count =
                outgoing_count + excluded.outgoing_count
        """,
        outgoing_counts.items(),
    )

    conn.commit()

    print(
        f"Processed chunk {chunk_number}: "
        f"{total_customer_transactions:,} customer transactions"
    )

# Select accounts that have both incoming and outgoing
# customer-to-customer activity in training.
candidates = pd.read_sql_query(
    """
    SELECT
        account_id,
        incoming_count AS incoming_unique_counterparties,
        outgoing_count AS outgoing_unique_counterparties,
        incoming_count * outgoing_count AS potential_two_hop_walks
    FROM account_activity
    WHERE incoming_count > 0
      AND outgoing_count > 0
    ORDER BY potential_two_hop_walks DESC
    """,
    conn,
)

total_accounts = cursor.execute(
    "SELECT COUNT(*) FROM account_activity"
).fetchone()[0]

conn.close()

candidates.to_csv(OUTPUT_PATH, index=False)

print("\n========== TRAINING-ONLY BRIDGE AUDIT ==========")
print("Customer-to-customer transactions:", total_customer_transactions)
print("Unique customer accounts:", total_accounts)
print("Training bridge candidates:", len(candidates))
print(
    "Potential two-hop walks:",
    int(candidates["potential_two_hop_walks"].sum())
    if not candidates.empty else 0
)

if not candidates.empty:
    print(
        "Maximum incoming counterparties:",
        int(candidates["incoming_unique_counterparties"].max())
    )
    print(
        "Maximum outgoing counterparties:",
        int(candidates["outgoing_unique_counterparties"].max())
    )

    print("\nTop 15 candidates:")
    print(candidates.head(15).to_string(index=False))

print("\nFraud labels were not loaded or used.")
print("Saved:", OUTPUT_PATH)
