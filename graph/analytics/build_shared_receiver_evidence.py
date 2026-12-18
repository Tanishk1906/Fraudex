
from pathlib import Path
import pandas as pd
import json

ROOT = Path(__file__).resolve().parents[2]

INPUT = (
    ROOT / "data/processed/graph/"
    "historical_graph_features_steps_324_378.csv.gz"
)

OUTPUT_DIR = ROOT / "data/processed/graph"

OUTPUT = OUTPUT_DIR / "shared_receiver_step_evidence_steps_324_378.csv.gz"

SUMMARY = OUTPUT_DIR / "shared_receiver_step_summary_steps_324_378.json"


def main():
    print("Loading transaction records...", flush=True)

    df = pd.read_csv(
        INPUT,
        usecols=["step", "amount", "type", "nameOrig", "nameDest"],
    )

    df = df[
        ~df["nameOrig"].str.startswith("M")
        & ~df["nameDest"].str.startswith("M")
    ].copy()

    print("Aggregating receiver-step activity...", flush=True)

    evidence = (
        df.groupby(["nameDest", "step"], sort=False)
        .agg(
            distinct_senders=("nameOrig", "nunique"),
            transaction_count=("nameOrig", "size"),
            total_amount=("amount", "sum"),
            sender_accounts=(
                "nameOrig",
                lambda x: "|".join(sorted(set(x))),
            ),
            transaction_types=(
                "type",
                lambda x: "|".join(sorted(set(x))),
            ),
            minimum_amount=("amount", "min"),
            maximum_amount=("amount", "max"),
        )
        .reset_index()
    )

    print("Filtering groups with multiple senders...", flush=True)

    shared = evidence[evidence["distinct_senders"] >= 2].copy()

    shared = shared.sort_values(
        ["distinct_senders", "transaction_count", "total_amount"],
        ascending=False,
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    shared.to_csv(
        OUTPUT,
        index=False,
        compression="gzip",
    )

    summary = {
        "customer_to_customer_transactions": int(len(df)),
        "receiver_step_groups": int(len(evidence)),
        "shared_receiver_step_groups": int(len(shared)),
        "unique_shared_receivers": int(shared["nameDest"].nunique()),
        "maximum_senders_in_step": int(
            shared["distinct_senders"].max()
        ) if not shared.empty else 0,
        "fraud_labels_used": False,
        "time_interpretation": (
            "Same step means same dataset time bucket, "
            "not exact simultaneous activity."
        ),
        "output_file": str(OUTPUT),
    }

    with open(SUMMARY, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=4)

    print("\nSUMMARY")
    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\nTOP 15 RECEIVER-STEP GROUPS")
    print(shared.head(15).to_string(index=False))

    print("\nEvidence extraction completed.")


if __name__ == "__main__":
    main()
