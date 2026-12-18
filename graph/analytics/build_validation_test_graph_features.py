
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = PROJECT_ROOT / "data" / "raw" / "paysim.csv"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "graph"

VALIDATION_OUTPUT = (
    OUTPUT_DIR / "historical_graph_features_steps_324_378.csv.gz"
)

TEST_OUTPUT = (
    OUTPUT_DIR / "historical_graph_features_steps_379_743.csv.gz"
)

TRAIN_END_STEP = 323
VALIDATION_END_STEP = 378

CHUNK_SIZE = 250_000

EXPECTED_COUNTS = {
    "validation": {"transactions": 980_416, "frauds": 564},
    "test": {"transactions": 918_617, "frauds": 4006},
}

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


def iter_complete_steps():
    """
    Read the original dataset in chunks while keeping complete
    time steps together.

    The final step of each chunk is retained because it may
    continue in the next chunk.
    """

    pending = None
    previous_last_step = None

    for chunk_number, chunk in enumerate(
        pd.read_csv(
            INPUT_FILE,
            usecols=REQUIRED_COLUMNS,
            chunksize=CHUNK_SIZE,
        ),
        start=1,
    ):

        if chunk.empty:
            continue

        if not chunk["step"].is_monotonic_increasing:
            raise ValueError(
                f"Step ordering is invalid in chunk {chunk_number}."
            )

        first_step = int(chunk["step"].iloc[0])
        last_step = int(chunk["step"].iloc[-1])

        if (
            previous_last_step is not None
            and first_step < previous_last_step
        ):
            raise ValueError(
                "The original dataset is not globally sorted by step."
            )

        previous_last_step = last_step

        if pending is not None:
            chunk = pd.concat(
                [pending, chunk],
                ignore_index=True,
            )

        current_last_step = int(chunk["step"].iloc[-1])

        complete = chunk[
            chunk["step"] < current_last_step
        ]

        pending = chunk[
            chunk["step"] == current_last_step
        ].copy()

        for step, group in complete.groupby(
            "step",
            sort=False,
        ):
            yield int(step), group

        print(
            f"Input chunk {chunk_number} read | "
            f"last step retained: {current_last_step}"
        )

    if pending is not None and not pending.empty:

        for step, group in pending.groupby(
            "step",
            sort=False,
        ):
            yield int(step), group


def update_history(
    group,
    outgoing_count,
    outgoing_amount,
    outgoing_counterparties,
    incoming_count,
    incoming_amount,
    incoming_counterparties,
):
    """Update account history after a complete time step."""

    senders = group["nameOrig"].to_numpy()
    receivers = group["nameDest"].to_numpy()
    amounts = group["amount"].to_numpy(dtype=np.float64)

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


def generate_step_features(
    group,
    outgoing_count,
    outgoing_amount,
    outgoing_counterparties,
    incoming_count,
    incoming_amount,
    incoming_counterparties,
):
    """
    Generate historical features using only previously
    completed time steps.
    """

    result = group.copy()

    senders = group["nameOrig"].to_numpy()
    receivers = group["nameDest"].to_numpy()

    feature_arrays = {
        feature: np.zeros(len(group), dtype=np.float64)
        for feature in FEATURE_COLUMNS
    }

    for i, (sender, receiver) in enumerate(
        zip(senders, receivers)
    ):

        feature_arrays[
            "sender_previous_outgoing_count"
        ][i] = outgoing_count[sender]

        feature_arrays[
            "sender_previous_outgoing_amount"
        ][i] = outgoing_amount[sender]

        feature_arrays[
            "sender_previous_unique_receivers"
        ][i] = len(outgoing_counterparties[sender])

        feature_arrays[
            "sender_previous_incoming_count"
        ][i] = incoming_count[sender]

        feature_arrays[
            "sender_previous_incoming_amount"
        ][i] = incoming_amount[sender]

        feature_arrays[
            "sender_previous_unique_senders"
        ][i] = len(incoming_counterparties[sender])

        feature_arrays[
            "receiver_previous_incoming_count"
        ][i] = incoming_count[receiver]

        feature_arrays[
            "receiver_previous_incoming_amount"
        ][i] = incoming_amount[receiver]

        feature_arrays[
            "receiver_previous_unique_senders"
        ][i] = len(incoming_counterparties[receiver])

        feature_arrays[
            "receiver_previous_outgoing_count"
        ][i] = outgoing_count[receiver]

        feature_arrays[
            "receiver_previous_outgoing_amount"
        ][i] = outgoing_amount[receiver]

        feature_arrays[
            "receiver_previous_unique_receivers"
        ][i] = len(outgoing_counterparties[receiver])

    for feature in FEATURE_COLUMNS:
        result[feature] = feature_arrays[feature]

    return result


def write_step(
    group,
    output_path,
    already_written,
):
    """Append one completed step to its compressed output file."""

    group.to_csv(
        output_path,
        index=False,
        mode="at" if already_written else "wt",
        header=not already_written,
        compression="gzip",
    )


def main():

    print("=" * 75)
    print("FRAUDEX - MEMORY-EFFICIENT GRAPH FEATURE EXTRACTION")
    print("=" * 75)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    # These are the only two files this script replaces.
    for path in [VALIDATION_OUTPUT, TEST_OUTPUT]:
        if path.exists():
            path.unlink()

    # Account-level historical state.
    outgoing_count = defaultdict(int)
    outgoing_amount = defaultdict(float)
    outgoing_counterparties = defaultdict(set)

    incoming_count = defaultdict(int)
    incoming_amount = defaultdict(float)
    incoming_counterparties = defaultdict(set)

    statistics = {
        "train": {"transactions": 0, "frauds": 0},
        "validation": {"transactions": 0, "frauds": 0},
        "test": {"transactions": 0, "frauds": 0},
    }

    written = {
        "validation": False,
        "test": False,
    }

    total_rows = 0
    previous_step = None

    print("\nStarting chronological processing...")

    for step, group in iter_complete_steps():

        # Verify continuous step ordering.
        if previous_step is not None:
            if step != previous_step + 1:
                raise ValueError(
                    f"Unexpected step sequence: "
                    f"{previous_step} followed by {step}"
                )

        previous_step = step

        row_count = len(group)
        fraud_count = int(group["isFraud"].sum())

        total_rows += row_count

        if step <= TRAIN_END_STEP:

            # Reconstruct the already-used training history.
            update_history(
                group,
                outgoing_count,
                outgoing_amount,
                outgoing_counterparties,
                incoming_count,
                incoming_amount,
                incoming_counterparties,
            )

            split_name = "train"

        else:

            # Generate features BEFORE updating current-step history.
            features = generate_step_features(
                group,
                outgoing_count,
                outgoing_amount,
                outgoing_counterparties,
                incoming_count,
                incoming_amount,
                incoming_counterparties,
            )

            if step <= VALIDATION_END_STEP:

                split_name = "validation"
                output_path = VALIDATION_OUTPUT

            else:

                split_name = "test"
                output_path = TEST_OUTPUT

            # Validate the current step before writing.
            assert features[FEATURE_COLUMNS].isnull().sum().sum() == 0
            assert (features[FEATURE_COLUMNS] >= 0).all().all()

            write_step(
                features,
                output_path,
                written[split_name],
            )

            written[split_name] = True

            del features

            # Update history only after generating the features.
            update_history(
                group,
                outgoing_count,
                outgoing_amount,
                outgoing_counterparties,
                incoming_count,
                incoming_amount,
                incoming_counterparties,
            )

        statistics[split_name]["transactions"] += row_count
        statistics[split_name]["frauds"] += fraud_count

        if step % 25 == 0 or step in [
            1, 323, 324, 378, 379, 743
        ]:
            print(
                f"Step {step}: "
                f"{row_count:,} transactions | "
                f"Frauds: {fraud_count:,} | "
                f"Split: {split_name}"
            )

        del group

    print("\nValidating final results...")

    assert previous_step == 743
    assert total_rows == 6_362_620

    for split_name in ["validation", "test"]:

        actual = statistics[split_name]
        expected = EXPECTED_COUNTS[split_name]

        assert actual["transactions"] == expected["transactions"], (
            f"{split_name} transaction count mismatch."
        )

        assert actual["frauds"] == expected["frauds"], (
            f"{split_name} fraud count mismatch."
        )

        assert written[split_name]

    print("Total row count check: PASSED")
    print("Chronological ordering check: PASSED")
    print("Validation row/fraud counts: PASSED")
    print("Test row/fraud counts: PASSED")
    print("Feature integrity checks: PASSED")
    print("Continuous account history: PASSED")

    print("\nFINAL SUMMARY")
    print("-" * 75)

    for split_name, stats in statistics.items():

        print(f"\n{split_name.upper()}")
        print(f"Transactions: {stats['transactions']:,}")
        print(f"Frauds: {stats['frauds']:,}")

    print(f"\nHistorical features: {len(FEATURE_COLUMNS)}")
    print(f"\nValidation output: {VALIDATION_OUTPUT}")
    print(f"Test output: {TEST_OUTPUT}")

    print("\nGraph feature continuation completed successfully.")


if __name__ == "__main__":
    main()
