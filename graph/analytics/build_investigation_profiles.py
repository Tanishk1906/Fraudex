
from pathlib import Path
import json

import pandas as pd


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = (
    ROOT / "data" / "processed" / "graph"
    / "historical_graph_features_steps_324_378.csv.gz"
)

OUTPUT_DIR = ROOT / "data" / "processed" / "graph"

OUTPUT_PATH = (
    OUTPUT_DIR / "account_investigation_profiles_steps_324_378.csv.gz"
)

SUMMARY_PATH = (
    OUTPUT_DIR / "account_investigation_summary_steps_324_378.json"
)


# --------------------------------------------------
# 2. LOAD TRANSACTIONS WITHOUT FRAUD LABELS
# --------------------------------------------------

def load_transactions():
    print("\nLoading chronological validation transactions...")

    columns = ["step", "type", "amount", "nameOrig", "nameDest"]

    df = pd.read_csv(INPUT_PATH, usecols=columns)

    if df.isnull().any().any():
        raise ValueError("Missing values found in investigation input.")

    print(f"Transactions loaded: {len(df):,}")

    return df


# --------------------------------------------------
# 3. BUILD OUTGOING ACCOUNT PROFILES
# --------------------------------------------------

def build_outgoing_profiles(df):
    print("\nBuilding outgoing account profiles...")

    profiles = (
        df.groupby("nameOrig")
        .agg(
            outgoing_transactions=("amount", "size"),
            outgoing_amount_sum=("amount", "sum"),
            outgoing_unique_counterparties=("nameDest", "nunique"),
            outgoing_active_steps=("step", "nunique"),
            outgoing_transaction_types=("type", "nunique"),
            max_outgoing_amount=("amount", "max"),
        )
        .rename_axis("account_id")
    )

    return profiles


# --------------------------------------------------
# 4. BUILD INCOMING ACCOUNT PROFILES
# --------------------------------------------------

def build_incoming_profiles(df):
    print("\nBuilding incoming account profiles...")

    profiles = (
        df.groupby("nameDest")
        .agg(
            incoming_transactions=("amount", "size"),
            incoming_amount_sum=("amount", "sum"),
            incoming_unique_counterparties=("nameOrig", "nunique"),
            incoming_active_steps=("step", "nunique"),
            incoming_transaction_types=("type", "nunique"),
            max_incoming_amount=("amount", "max"),
        )
        .rename_axis("account_id")
    )

    return profiles


# --------------------------------------------------
# 5. COMBINE ACCOUNT PROFILES
# --------------------------------------------------

def combine_profiles(outgoing, incoming):
    print("\nCombining account profiles...")

    profiles = outgoing.join(incoming, how="outer").fillna(0)

    count_columns = [
        "outgoing_transactions",
        "outgoing_unique_counterparties",
        "outgoing_active_steps",
        "outgoing_transaction_types",
        "incoming_transactions",
        "incoming_unique_counterparties",
        "incoming_active_steps",
        "incoming_transaction_types",
    ]

    profiles[count_columns] = profiles[count_columns].astype("int64")

    profiles["total_transactions"] = (
        profiles["outgoing_transactions"]
        + profiles["incoming_transactions"]
    )

    profiles["total_amount"] = (
        profiles["outgoing_amount_sum"]
        + profiles["incoming_amount_sum"]
    )

    profiles["total_unique_counterparties"] = (
        profiles["outgoing_unique_counterparties"]
        + profiles["incoming_unique_counterparties"]
    )

    profiles = profiles.reset_index()

    return profiles


# --------------------------------------------------
# 6. VALIDATE AND SAVE
# --------------------------------------------------

def main():
    print("=" * 75)
    print("FRAUDEX - GRAPH INVESTIGATION PROFILE BUILDER")
    print("=" * 75)

    df = load_transactions()

    outgoing = build_outgoing_profiles(df)
    incoming = build_incoming_profiles(df)

    profiles = combine_profiles(outgoing, incoming)

    assert profiles["account_id"].is_unique
    assert profiles["total_transactions"].min() > 0
    assert profiles.select_dtypes(include="number").notna().all().all()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    profiles.to_csv(OUTPUT_PATH, index=False, compression="gzip")

    summary = {
        "investigation_window": "324-378",
        "transactions_analyzed": int(len(df)),
        "unique_accounts": int(len(profiles)),
        "accounts_with_incoming_activity": int(
            (profiles["incoming_transactions"] > 0).sum()
        ),
        "accounts_with_outgoing_activity": int(
            (profiles["outgoing_transactions"] > 0).sum()
        ),
        "accounts_with_both_roles": int(
            (
                (profiles["incoming_transactions"] > 0)
                & (profiles["outgoing_transactions"] > 0)
            ).sum()
        ),
        "fraud_labels_used": False,
        "fraud_labels_in_input": False,
        "output_file": str(OUTPUT_PATH),
    }

    with open(SUMMARY_PATH, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    print("\nVALIDATION")
    print("-" * 50)
    print("Unique account IDs: PASSED")
    print("Positive transaction counts: PASSED")
    print("No missing numerical values: PASSED")
    print("Fraud labels excluded: PASSED")

    print("\nSUMMARY")

    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\nInvestigation profiles created successfully.")


if __name__ == "__main__":
    main()
