
from pathlib import Path

import sys
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Add the project root to Python's import search path.
sys.path.insert(0, str(PROJECT_ROOT))

from ml.features.build_features import build_features

DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "paysim.csv"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

CHUNK_SIZE = 250_000

FEATURE_COLUMNS = [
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
]

TARGET_COLUMN = "isFraud"


def calculate_split_boundaries():
    """Calculate chronological boundaries using whole time steps."""

    print("\nCalculating chronological boundaries...")

    df = pd.read_csv(
        DATASET_PATH,
        usecols=["step", TARGET_COLUMN],
    )

    step_counts = (
        df.groupby("step")
        .size()
        .sort_index()
    )

    cumulative = step_counts.cumsum()
    total = len(df)

    train_end = int(
        cumulative[cumulative >= total * 0.70].index[0]
    )

    validation_end = int(
        cumulative[cumulative >= total * 0.85].index[0]
    )

    print(f"Training ends at step: {train_end}")
    print(f"Validation ends at step: {validation_end}")

    del df

    return train_end, validation_end


def prepare_splits():
    """Engineer features and write chronological splits in chunks."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    train_end, validation_end = calculate_split_boundaries()

    split_paths = {
        "train": OUTPUT_DIR / "train.csv.gz",
        "validation": OUTPUT_DIR / "validation.csv.gz",
        "test": OUTPUT_DIR / "test.csv.gz",
    }

    # Remove previous outputs to avoid accidentally appending old data.
    for path in split_paths.values():
        if path.exists():
            path.unlink()

    statistics = {
        name: {"transactions": 0, "frauds": 0}
        for name in split_paths
    }

    written = {name: False for name in split_paths}

    print("\nProcessing dataset in chunks...")

    for chunk_number, chunk in enumerate(
        pd.read_csv(DATASET_PATH, chunksize=CHUNK_SIZE),
        start=1,
    ):

        engineered = build_features(chunk)

        masks = {
            "train": engineered["step"] <= train_end,

            "validation": (
                (engineered["step"] > train_end)
                & (engineered["step"] <= validation_end)
            ),

            "test": engineered["step"] > validation_end,
        }

        for split_name, mask in masks.items():

            if not mask.any():
                continue

            output = engineered.loc[
                mask,
                FEATURE_COLUMNS + [TARGET_COLUMN],
            ]

            output_path = split_paths[split_name]

            output.to_csv(
                output_path,
                index=False,
                mode="at" if written[split_name] else "wt",
                header=not written[split_name],
                compression="gzip",
            )

            written[split_name] = True

            statistics[split_name]["transactions"] += len(output)

            statistics[split_name]["frauds"] += int(
                output[TARGET_COLUMN].sum()
            )

        print(f"Processed chunk {chunk_number}")

    print("\n" + "=" * 70)
    print("FRAUDEX - TEMPORAL DATASET PREPARATION REPORT")
    print("=" * 70)

    for split_name, stats in statistics.items():

        total = stats["transactions"]
        frauds = stats["frauds"]

        fraud_rate = (
            frauds / total * 100 if total else 0
        )

        print(f"\n{split_name.upper()}")
        print("-" * 40)
        print(f"Transactions: {total:,}")
        print(f"Frauds: {frauds:,}")
        print(f"Fraud rate: {fraud_rate:.6f}%")
        print(f"File: {split_paths[split_name]}")

    print("\nDataset preparation completed!")


if __name__ == "__main__":
    prepare_splits()
