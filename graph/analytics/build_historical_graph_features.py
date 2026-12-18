
from pathlib import Path
from collections import defaultdict

import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

RAW_DATA_PATH = ROOT / "data" / "raw" / "paysim.csv"

OUTPUT_DIR = ROOT / "data" / "processed" / "graph"

OUTPUT_PATH = (
    OUTPUT_DIR / "historical_graph_features_steps_300_323.csv.gz"
)

START_STEP = 300
END_STEP = 323

REQUIRED_COLUMNS = [
    "step",
    "nameOrig",
    "nameDest",
    "amount",
    "type",
    "isFraud",
]


# ============================================================
# 2. LOAD CHRONOLOGICAL DATA
# ============================================================

def load_data():

    print("\nLoading transaction data...")

    df = pd.read_csv(
        RAW_DATA_PATH,
        usecols=REQUIRED_COLUMNS,
    )

    df = df[
        df["step"].between(START_STEP, END_STEP)
    ].copy()

    df = df.sort_values("step").reset_index(drop=True)

    # Keep a stable identifier within this selected window.
    df.insert(0, "transaction_id", range(len(df)))

    print(f"Transactions loaded: {len(df):,}")
    print(f"Step range: {df['step'].min()}–{df['step'].max()}")
    print(f"Fraud transactions: {df['isFraud'].sum():,}")

    return df


# ============================================================
# 3. HISTORICAL ACCOUNT STATE
# ============================================================

def create_account_history():

    # Outgoing historical activity
    outgoing_count = defaultdict(int)
    outgoing_amount = defaultdict(float)
    outgoing_counterparties = defaultdict(set)

    # Incoming historical activity
    incoming_count = defaultdict(int)
    incoming_amount = defaultdict(float)
    incoming_counterparties = defaultdict(set)

    return (
        outgoing_count,
        outgoing_amount,
        outgoing_counterparties,
        incoming_count,
        incoming_amount,
        incoming_counterparties,
    )


# ============================================================
# 4. BUILD LEAKAGE-SAFE FEATURES
# ============================================================

def build_features(df):

    print("\nBuilding historical graph features...")

    (
        outgoing_count,
        outgoing_amount,
        outgoing_counterparties,
        incoming_count,
        incoming_amount,
        incoming_counterparties,
    ) = create_account_history()

    feature_records = []

    # Process one complete step at a time.
    for step, group in df.groupby("step", sort=True):

        rows = list(
            group[
                ["transaction_id", "nameOrig", "nameDest", "amount"]
            ].itertuples(index=False, name=None)
        )

        # ----------------------------------------------------
        # PHASE A: READ HISTORY AND GENERATE FEATURES
        # No transaction from the current step has been added.
        # ----------------------------------------------------

        current_step_features = []

        for transaction_id, sender, receiver, amount in rows:

            sender = str(sender)
            receiver = str(receiver)

            features = {
                "transaction_id": transaction_id,
                "step": int(step),

                "sender_previous_outgoing_count":
                    outgoing_count[sender],

                "sender_previous_outgoing_amount":
                    outgoing_amount[sender],

                "sender_previous_unique_receivers":
                    len(outgoing_counterparties[sender]),

                "sender_previous_incoming_count":
                    incoming_count[sender],

                "sender_previous_incoming_amount":
                    incoming_amount[sender],

                "sender_previous_unique_senders":
                    len(incoming_counterparties[sender]),

                "receiver_previous_incoming_count":
                    incoming_count[receiver],

                "receiver_previous_incoming_amount":
                    incoming_amount[receiver],

                "receiver_previous_unique_senders":
                    len(incoming_counterparties[receiver]),

                "receiver_previous_outgoing_count":
                    outgoing_count[receiver],

                "receiver_previous_outgoing_amount":
                    outgoing_amount[receiver],

                "receiver_previous_unique_receivers":
                    len(outgoing_counterparties[receiver]),
            }

            current_step_features.append(features)

        # Save all features before updating history.
        feature_records.extend(current_step_features)

        # ----------------------------------------------------
        # PHASE B: UPDATE HISTORY
        # Only after every transaction in this step is scored.
        # ----------------------------------------------------

        for transaction_id, sender, receiver, amount in rows:

            sender = str(sender)
            receiver = str(receiver)
            amount = float(amount)

            outgoing_count[sender] += 1
            outgoing_amount[sender] += amount
            outgoing_counterparties[sender].add(receiver)

            incoming_count[receiver] += 1
            incoming_amount[receiver] += amount
            incoming_counterparties[receiver].add(sender)

        print(
            f"Step {step}: "
            f"{len(rows):,} transactions processed | "
            f"history updated"
        )

    features_df = pd.DataFrame(feature_records)

    return features_df


# ============================================================
# 5. MERGE FEATURES WITH TRANSACTIONS
# ============================================================

def merge_features(df, features_df):

    result = df.merge(
        features_df,
        on=["transaction_id", "step"],
        how="left",
        validate="one_to_one",
    )

    return result


# ============================================================
# 6. VALIDATE FEATURES
# ============================================================

def validate_features(df, result):

    print("\nValidating historical features...")

    feature_columns = [
        column
        for column in result.columns
        if column.startswith("sender_previous_")
        or column.startswith("receiver_previous_")
    ]

    assert len(result) == len(df), "Transaction count mismatch."

    assert result[feature_columns].isnull().sum().sum() == 0, (
        "Missing graph features detected."
    )

    # The first step has no earlier history inside this
    # selected experimental window.
    first_step = result["step"].min()

    first_step_rows = result[
        result["step"] == first_step
    ]

    assert (
        first_step_rows[feature_columns] == 0
    ).all().all(), "First-step features should be zero."

    # All historical counts must be non-negative.
    count_columns = [
        column for column in feature_columns
        if "count" in column or "unique_" in column
    ]

    assert (
        result[count_columns] >= 0
    ).all().all(), "Negative historical counts found."

    # Verify transaction labels and ordering were preserved.
    assert result["isFraud"].equals(df["isFraud"])

    print("Transaction count check: PASSED")
    print("Missing feature check: PASSED")
    print("First-step leakage check: PASSED")
    print("Non-negative count check: PASSED")
    print("Target preservation check: PASSED")

    print(f"Historical feature columns: {len(feature_columns)}")


# ============================================================
# 7. SAVE OUTPUT
# ============================================================

def save_output(result):

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    result.to_csv(
        OUTPUT_PATH,
        index=False,
        compression="gzip",
    )

    print(f"\nSaved features to:\n{OUTPUT_PATH}")


# ============================================================
# 8. MAIN
# ============================================================

def main():

    print("=" * 75)
    print("FRAUDEX - HISTORICAL GRAPH FEATURE EXTRACTION")
    print("=" * 75)

    df = load_data()

    features_df = build_features(df)

    result = merge_features(df, features_df)

    validate_features(df, result)

    save_output(result)

    print("\nFEATURE SAMPLE")
    print("-" * 75)

    print(
        result[
            [
                "step",
                "nameOrig",
                "nameDest",
                "isFraud",
                "sender_previous_outgoing_count",
                "receiver_previous_incoming_count",
                "receiver_previous_unique_senders",
            ]
        ].head(10).to_string(index=False)
    )

    print("\nHistorical graph feature extraction completed.")


if __name__ == "__main__":
    main()
