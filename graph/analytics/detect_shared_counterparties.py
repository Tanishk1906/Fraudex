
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
    OUTPUT_DIR / "shared_counterparty_evidence_steps_324_378.csv.gz"
)

SUMMARY_PATH = (
    OUTPUT_DIR / "shared_counterparty_summary_steps_324_378.json"
)


# --------------------------------------------------
# 2. LOAD TRANSACTIONS WITHOUT LABELS
# --------------------------------------------------

def load_transactions():
    print("\nLoading transactions...")

    df = pd.read_csv(
        INPUT_PATH,
        usecols=["step", "amount", "type", "nameOrig", "nameDest"],
    )

    if df.isnull().any().any():
        raise ValueError("Missing values found in input.")

    # Exclude merchant accounts from this customer-to-customer
    # relationship analysis.
    customer_transactions = df[
        ~df["nameOrig"].str.startswith("M")
        & ~df["nameDest"].str.startswith("M")
    ].copy()

    print(f"All transactions: {len(df):,}")
    print(
        "Customer-to-customer transactions:",
        f"{len(customer_transactions):,}",
    )

    return customer_transactions


# --------------------------------------------------
# 3. IDENTIFY SHARED CUSTOMER RECEIVERS
# --------------------------------------------------

def detect_shared_counterparties(df):
    print("\nAnalyzing shared customer receivers...")

    evidence = (
        df.groupby("nameDest")
        .agg(
            distinct_senders=("nameOrig", "nunique"),
            incoming_transactions=("nameOrig", "size"),
            total_amount_received=("amount", "sum"),
            active_steps=("step", "nunique"),
            transaction_types=("type", "nunique"),
            first_seen_step=("step", "min"),
            last_seen_step=("step", "max"),
        )
        .reset_index()
        .rename(columns={"nameDest": "shared_counterparty"})
    )

    # A receiver is shared when at least two distinct customer
    # accounts sent transactions to it.
    shared = evidence[
        evidence["distinct_senders"] >= 2
    ].copy()

    shared = shared.sort_values(
        ["distinct_senders", "incoming_transactions"],
        ascending=False,
    )

    return evidence, shared


# --------------------------------------------------
# 4. VALIDATE RESULTS
# --------------------------------------------------

def validate_results(evidence, shared):
    print("\nValidating investigation evidence...")

    assert evidence["shared_counterparty"].is_unique

    assert (
        evidence["distinct_senders"] >= 1
    ).all()

    assert (
        shared["distinct_senders"] >= 2
    ).all()

    assert shared["shared_counterparty"].is_unique

    assert not shared.isnull().any().any()

    print("Unique receiver IDs: PASSED")
    print("Shared receiver threshold: PASSED")
    print("No duplicate receiver records: PASSED")
    print("No missing evidence: PASSED")


# --------------------------------------------------
# 5. SAVE RESULTS
# --------------------------------------------------

def save_results(df, evidence, shared):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    shared.to_csv(
        OUTPUT_PATH,
        index=False,
        compression="gzip",
    )

    summary = {
        "window": "324-378",
        "customer_to_customer_transactions": int(len(df)),
        "unique_customer_receivers": int(len(evidence)),
        "shared_customer_receivers": int(len(shared)),
        "receivers_with_2_or_more_senders": int(
            (evidence["distinct_senders"] >= 2).sum()
        ),
        "maximum_distinct_senders": int(
            evidence["distinct_senders"].max()
        ) if len(evidence) else 0,
        "fraud_labels_used": False,
        "output_file": str(OUTPUT_PATH),
    }

    with open(SUMMARY_PATH, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    print("\nSUMMARY")

    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\nTop 10 shared customer receivers:")

    print(
        shared.head(10).to_string(index=False)
    )


# --------------------------------------------------
# 6. MAIN
# --------------------------------------------------

def main():
    print("=" * 75)
    print("FRAUDEX - SHARED COUNTERPARTY INVESTIGATION")
    print("=" * 75)

    df = load_transactions()

    evidence, shared = detect_shared_counterparties(df)

    validate_results(evidence, shared)

    save_results(df, evidence, shared)

    print("\nShared-counterparty analysis completed.")


if __name__ == "__main__":
    main()
