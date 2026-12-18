
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = PROJECT_ROOT / "data" / "raw" / "paysim.csv"

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "graph"

OUTPUT_FILE = (
    OUTPUT_DIR / "historical_graph_features_steps_001_323.csv.gz"
)

END_STEP = 323

REQUIRED_COLUMNS = [
    "step",
    "type",
    "amount",
    "nameOrig",
    "nameDest",
    "isFraud",
]

FEATURE_COLUMNS = [
    "sender_previous_outgoing_count",
    "sender_previous_outgoing_amount",
    "sender_previous_unique_receivers",
    "sender_previous_incoming_count",
    "sender_previous_incoming_amount",
    "sender_previous_unique_senders",
    "receiver_previous_incoming_count",
    "receiver_previous_incoming_amount",
    "receiver_previous_unique_senders",
    "receiver_previous_outgoing_count",
    "receiver_previous_outgoing_amount",
    "receiver_previous_unique_receivers",
]


def main():

    print("=" * 75)
    print("FRAUDEX - FULL CHRONOLOGICAL GRAPH FEATURE EXTRACTION")
    print("=" * 75)

    print("\nLoading transaction data...")

    df = pd.read_csv(
        INPUT_FILE,
        usecols=REQUIRED_COLUMNS,
    )

    print(f"Transactions loaded: {len(df):,}")

    # Keep only the training period.
    df = df[df["step"] <= END_STEP].copy()

    # Enforce chronological ordering.
    df = df.sort_values(
        "step",
        kind="stable",
    ).reset_index(drop=True)

    print(f"Training-period transactions: {len(df):,}")
    print(
        f"Step range: "
        f"{df['step'].min()}–{df['step'].max()}"
    )

    print(
        f"Fraud transactions: "
        f"{int(df['isFraud'].sum()):,}"
    )

    # Account-level historical state.
    outgoing_count = defaultdict(int)
    outgoing_amount = defaultdict(float)
    outgoing_counterparties = defaultdict(set)

    incoming_count = defaultdict(int)
    incoming_amount = defaultdict(float)
    incoming_counterparties = defaultdict(set)

    feature_arrays = {
        feature: np.zeros(len(df), dtype=np.float64)
        for feature in FEATURE_COLUMNS
    }

    print("\nBuilding chronological account history...")

    # Process one complete step at a time.
    for step, group in df.groupby("step", sort=True):

        indices = group.index.to_numpy()

        senders = group["nameOrig"].to_numpy()
        receivers = group["nameDest"].to_numpy()
        amounts = group["amount"].to_numpy(dtype=np.float64)

        # Phase 1:
        # Calculate all features before updating history.
        for index, sender, receiver in zip(
            indices,
            senders,
            receivers,
        ):

            feature_arrays[
                "sender_previous_outgoing_count"
            ][index] = outgoing_count[sender]

            feature_arrays[
                "sender_previous_outgoing_amount"
            ][index] = outgoing_amount[sender]

            feature_arrays[
                "sender_previous_unique_receivers"
            ][index] = len(outgoing_counterparties[sender])

            feature_arrays[
                "sender_previous_incoming_count"
            ][index] = incoming_count[sender]

            feature_arrays[
                "sender_previous_incoming_amount"
            ][index] = incoming_amount[sender]

            feature_arrays[
                "sender_previous_unique_senders"
            ][index] = len(incoming_counterparties[sender])

            feature_arrays[
                "receiver_previous_incoming_count"
            ][index] = incoming_count[receiver]

            feature_arrays[
                "receiver_previous_incoming_amount"
            ][index] = incoming_amount[receiver]

            feature_arrays[
                "receiver_previous_unique_senders"
            ][index] = len(incoming_counterparties[receiver])

            feature_arrays[
                "receiver_previous_outgoing_count"
            ][index] = outgoing_count[receiver]

            feature_arrays[
                "receiver_previous_outgoing_amount"
            ][index] = outgoing_amount[receiver]

            feature_arrays[
                "receiver_previous_unique_receivers"
            ][index] = len(outgoing_counterparties[receiver])

        # Phase 2:
        # Update history only after every transaction in this
        # step has received its historical features.
        for sender, receiver, amount in zip(
            senders,
            receivers,
            amounts,
        ):

            outgoing_count[sender] += 1
            outgoing_amount[sender] += amount
            outgoing_counterparties[sender].add(receiver)

            incoming_count[receiver] += 1
            incoming_amount[receiver] += amount
            incoming_counterparties[receiver].add(sender)

        print(
            f"Step {int(step)}: "
            f"{len(group):,} transactions processed | "
            f"history updated"
        )

    print("\nAttaching graph features...")

    for feature in FEATURE_COLUMNS:
        df[feature] = feature_arrays[feature]

    print("\nValidating output...")

    assert len(df) == len(feature_arrays[FEATURE_COLUMNS[0]])
    assert df[FEATURE_COLUMNS].isnull().sum().sum() == 0
    assert (df[FEATURE_COLUMNS] >= 0).all().all()
    assert df["step"].max() == END_STEP

    # No account can have history before the first dataset step.
    first_step = df["step"] == df["step"].min()

    assert (
        df.loc[first_step, FEATURE_COLUMNS]
        .to_numpy() == 0
    ).all()

    # The target should be unchanged.
    assert df["isFraud"].isin([0, 1]).all()

    print("Row count check: PASSED")
    print("Missing feature check: PASSED")
    print("Non-negative feature check: PASSED")
    print("First-step history check: PASSED")
    print("Target validity check: PASSED")

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("\nSaving graph features...")

    df.to_csv(
        OUTPUT_FILE,
        index=False,
        compression="gzip",
    )

    print(f"\nSaved to:\n{OUTPUT_FILE}")

    print("\nFINAL SUMMARY")
    print("-" * 75)
    print(f"Transactions: {len(df):,}")
    print(f"Fraud transactions: {int(df['isFraud'].sum()):,}")
    print(f"Historical features: {len(FEATURE_COLUMNS)}")
    print(f"Unique senders: {df['nameOrig'].nunique():,}")
    print(f"Unique receivers: {df['nameDest'].nunique():,}")

    print("\nFull chronological feature extraction completed.")


if __name__ == "__main__":
    main()
