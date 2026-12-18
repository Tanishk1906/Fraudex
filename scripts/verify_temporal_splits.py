
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "processed"

EXPECTED = {
    "train": {
        "rows": 4_463_587,
        "frauds": 3_643,
        "min_step": 1,
        "max_step": 323,
    },
    "validation": {
        "rows": 980_416,
        "frauds": 564,
        "min_step": 324,
        "max_step": 378,
    },
    "test": {
        "rows": 918_617,
        "frauds": 4_006,
        "min_step": 379,
        "max_step": 743,
    },
}

EXPECTED_COLUMNS = {
    "step",
    "type",
    "amount",
    "log_amount",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
    "origin_balance_residual",
    "origin_balance_consistent",
    "destination_balance_change",
    "destination_balance_unchanged",
    "isFraud",
}

FORBIDDEN_COLUMNS = {
    "nameOrig",
    "nameDest",
    "isFlaggedFraud",
}


def verify_file(split_name, expected):
    path = DATA_DIR / f"{split_name}.csv.gz"

    print(f"\nChecking {split_name.upper()}")
    print("-" * 60)

    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")

    total_rows = 0
    total_frauds = 0
    min_step = float("inf")
    max_step = float("-inf")
    actual_columns = None

    for chunk in pd.read_csv(path, chunksize=250_000):

        if actual_columns is None:
            actual_columns = set(chunk.columns)

        total_rows += len(chunk)
        total_frauds += int(chunk["isFraud"].sum())

        min_step = min(min_step, int(chunk["step"].min()))
        max_step = max(max_step, int(chunk["step"].max()))

    checks = {
        "Row count": total_rows == expected["rows"],
        "Fraud count": total_frauds == expected["frauds"],
        "Minimum step": min_step == expected["min_step"],
        "Maximum step": max_step == expected["max_step"],
        "Expected columns": actual_columns == EXPECTED_COLUMNS,
        "No forbidden columns": not (
            actual_columns & FORBIDDEN_COLUMNS
        ),
    }

    print(f"Transactions: {total_rows:,}")
    print(f"Frauds: {total_frauds:,}")
    print(f"Fraud rate: {total_frauds / total_rows * 100:.6f}%")
    print(f"Step range: {min_step} - {max_step}")

    print("\nVerification checks:")

    for check_name, passed in checks.items():
        status = "PASS" if passed else "FAIL"
        print(f"{check_name}: {status}")

    if not all(checks.values()):
        raise AssertionError(
            f"Verification failed for {split_name}"
        )

    print(f"\n{split_name.upper()} verification successful!")


def main():
    print("=" * 70)
    print("FRAUDEX - PROCESSED DATASET VERIFICATION")
    print("=" * 70)

    for split_name, expected in EXPECTED.items():
        verify_file(split_name, expected)

    print("\n" + "=" * 70)
    print("ALL DATASETS VERIFIED SUCCESSFULLY!")
    print("=" * 70)


if __name__ == "__main__":
    main()
