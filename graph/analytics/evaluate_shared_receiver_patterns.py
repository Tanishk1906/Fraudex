
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

RAW = ROOT / "data" / "raw" / "paysim.csv"

EVIDENCE = (
    ROOT / "data" / "processed" / "graph"
    / "shared_receiver_step_evidence_steps_324_378.csv.gz"
)

CHUNK_SIZE = 250_000


def main():
    print("Reading validation-window transactions...", flush=True)

    parts = []

    for chunk in pd.read_csv(
        RAW,
        usecols=[
            "step", "type", "amount",
            "nameOrig", "nameDest", "isFraud"
        ],
        chunksize=CHUNK_SIZE,
    ):
        chunk = chunk[
            chunk["step"].between(324, 378)
            & ~chunk["nameOrig"].str.startswith("M")
            & ~chunk["nameDest"].str.startswith("M")
        ]

        if not chunk.empty:
            parts.append(chunk)

    df = pd.concat(parts, ignore_index=True)

    print(f"Customer-to-customer transactions: {len(df):,}")

    print("\nCalculating baseline fraud rate...", flush=True)

    total_transactions = len(df)
    total_frauds = int(df["isFraud"].sum())

    print(f"Baseline fraud transactions: {total_frauds:,}")
    print(
        f"Baseline fraud rate: "
        f"{total_frauds / total_transactions:.6%}"
    )

    print("\nAggregating receiver-step fraud outcomes...", flush=True)

    df["fraud_sender"] = df["nameOrig"].where(df["isFraud"] == 1)

    outcomes = (
    df.groupby(["nameDest", "step"])
    .agg(
        evaluated_transaction_count=("isFraud", "size"),
        fraud_transactions=("isFraud", "sum"),
        fraud_senders=("fraud_sender", "nunique"),
    )
    .reset_index()
)

    evidence = pd.read_csv(EVIDENCE)

    evaluated = evidence.merge(
        outcomes,
        on=["nameDest", "step"],
        how="left",
        validate="one_to_one",
    )

    assert evaluated["fraud_transactions"].notna().all()
    assert (
    evaluated["transaction_count"]
    == evaluated["evaluated_transaction_count"]
    ).all()

    shared_transactions = int(
    evaluated["evaluated_transaction_count"].sum()
    )

    shared_frauds = int(
        evaluated["fraud_transactions"].sum()
    )

    groups_with_fraud = int(
        (evaluated["fraud_transactions"] > 0).sum()
    )

    print("\nSHARED RECEIVER PATTERN RESULTS")
    print(f"Shared receiver-step groups: {len(evaluated):,}")
    print(f"Transactions in these groups: {shared_transactions:,}")
    print(f"Fraud transactions in these groups: {shared_frauds:,}")

    if shared_transactions:
        print(
            "Fraud rate in shared groups: "
            f"{shared_frauds / shared_transactions:.6%}"
        )

    print(
        "Groups containing at least one fraud: "
        f"{groups_with_fraud:,}"
    )

    print(
        "Percentage of groups containing fraud: "
        f"{groups_with_fraud / len(evaluated):.6%}"
    )

    print("\nCOMPARISON")
    print(f"All customer-to-customer fraud rate: {total_frauds / total_transactions:.6%}")

    if shared_transactions:
        print(
            "Shared-group transaction fraud rate: "
            f"{shared_frauds / shared_transactions:.6%}"
        )

    print("\nTOP SHARED GROUPS WITH FRAUD")
    print(
        evaluated[evaluated["fraud_transactions"] > 0]
        .sort_values(
            ["fraud_transactions", "fraud_senders"],
            ascending=False,
        )
        .head(15)
        .to_string(index=False)
    )

    print(
        "\nNote: labels were used only for post-hoc evaluation, "
        "not for discovering the graph patterns."
    )


if __name__ == "__main__":
    main()
