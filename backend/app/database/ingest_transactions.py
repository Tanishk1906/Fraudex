
import sqlite3
import time
from pathlib import Path

import pandas as pd

from transaction_store import DATABASE_PATH, initialize_database


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CSV_PATH = PROJECT_ROOT / "data" / "raw" / "paysim.csv"

CHUNK_SIZE = 100_000

SOURCE_COLUMNS = [
    "step",
    "type",
    "amount",
    "nameOrig",
    "oldbalanceOrg",
    "newbalanceOrig",
    "nameDest",
    "oldbalanceDest",
    "newbalanceDest",
]

INSERT_QUERY = """
    INSERT INTO transactions (
        transaction_id,
        step,
        transaction_type,
        amount,
        sender_id,
        old_balance_org,
        new_balance_orig,
        receiver_id,
        old_balance_dest,
        new_balance_dest
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""


def main():
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {CSV_PATH}")

    initialize_database()

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=120,
    )

    total_inserted = 0
    start_time = time.time()

    try:
        # Use a single transaction for faster, atomic ingestion.
        connection.execute("BEGIN")

        for chunk_number, chunk in enumerate(
            pd.read_csv(
                CSV_PATH,
                usecols=SOURCE_COLUMNS,
                chunksize=CHUNK_SIZE,
            ),
            start=1,
        ):
            start_id = total_inserted + 1

            records = [
                (
                    start_id + index,
                    int(row.step),
                    row.type,
                    float(row.amount),
                    row.nameOrig,
                    float(row.oldbalanceOrg),
                    float(row.newbalanceOrig),
                    row.nameDest,
                    float(row.oldbalanceDest),
                    float(row.newbalanceDest),
                )
                for index, row in enumerate(chunk.itertuples(index=False))
            ]

            connection.executemany(INSERT_QUERY, records)
            total_inserted += len(records)

            elapsed = time.time() - start_time

            print(
                f"Chunk {chunk_number} | "
                f"Inserted: {total_inserted:,} | "
                f"Elapsed: {elapsed:.1f}s"
            )

        connection.commit()

        database_count = connection.execute(
            "SELECT COUNT(*) FROM transactions"
        ).fetchone()[0]

        print("\n========== INGESTION SUMMARY ==========")
        print(f"Total inserted: {total_inserted:,}")
        print(f"Database rows: {database_count:,}")
        print(f"Elapsed: {time.time() - start_time:.2f} seconds")

        if total_inserted != database_count:
            raise RuntimeError("Database row count mismatch.")

        print("INGESTION VERIFIED.")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    main()
