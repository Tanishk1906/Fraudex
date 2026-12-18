
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

INPUT = (
    ROOT / "data/processed/graph/"
    "historical_graph_features_steps_324_378.csv.gz"
)

OUTPUT_DIR = ROOT / "data/processed/graph"

OUTPUT = OUTPUT_DIR / "account_relationship_evidence_steps_324_378.csv.gz"

SUMMARY = OUTPUT_DIR / "account_relationship_summary_steps_324_378.json"


def main():
    print("Loading transaction data...", flush=True)

    df = pd.read_csv(
        INPUT,
        usecols=["step", "amount", "nameOrig", "nameDest"],
    )

    df = df[
        ~df["nameOrig"].str.startswith("M")
        & ~df["nameDest"].str.startswith("M")
    ]

    print("Aggregating sender-receiver relationships...", flush=True)

    activity = (
        df.groupby(["nameDest", "nameOrig"], sort=False)
        .agg(
            transaction_count=("amount", "size"),
            total_amount=("amount", "sum"),
            first_step=("step", "min"),
            last_step=("step", "max"),
            active_steps=("step", "nunique"),
        )
        .reset_index()
    )

    print("Finding receivers shared by multiple senders...", flush=True)

    activity["distinct_senders"] = (
        activity.groupby("nameDest")["nameOrig"].transform("size")
    )

    shared = activity[
        activity["distinct_senders"] >= 2
    ].copy()

    shared = shared.sort_values(
        ["nameDest", "nameOrig"]
    )

    print("Preparing evidence...", flush=True)

    shared.to_csv(
        OUTPUT,
        index=False,
        compression="gzip",
    )

    summary = {
        "customer_to_customer_transactions": int(len(df)),
        "unique_sender_receiver_relationships": int(len(activity)),
        "shared_receiver_relationships": int(len(shared)),
        "unique_shared_receivers": int(shared["nameDest"].nunique()),
        "maximum_senders_per_receiver": int(
            shared.groupby("nameDest")["nameOrig"].nunique().max()
        ) if not shared.empty else 0,
        "fraud_labels_used": False,
        "output_file": str(OUTPUT),
    }

    with open(SUMMARY, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=4)

    print("\nSUMMARY")
    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\nTop shared receivers:")
    print(
        shared.sort_values(
            ["distinct_senders", "transaction_count"],
            ascending=False,
        ).head(10).to_string(index=False)
    )


if __name__ == "__main__":
    main()
