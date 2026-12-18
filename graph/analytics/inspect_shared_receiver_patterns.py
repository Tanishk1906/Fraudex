
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

INPUT = (
    ROOT / "data/processed/graph/"
    "account_relationship_evidence_steps_324_378.csv.gz"
)

df = pd.read_csv(INPUT)

# One row represents one sender -> receiver relationship.
receiver_summary = (
    df.groupby("nameDest")
    .agg(
        distinct_senders=("nameOrig", "nunique"),
        active_steps=("first_step", "nunique"),
        first_seen=("first_step", "min"),
        last_seen=("last_step", "max"),
        total_transactions=("transaction_count", "sum"),
    )
    .reset_index()
)

# Count distinct senders reaching the same receiver in the same step.
same_step = (
    df.groupby(["nameDest", "first_step"])["nameOrig"]
    .nunique()
    .reset_index(name="senders_in_step")
)

simultaneous = same_step[same_step["senders_in_step"] >= 2]

print("\nSHARED RECEIVER DISTRIBUTION")
print(
    receiver_summary["distinct_senders"]
    .value_counts()
    .sort_index()
    .to_string()
)

print("\nSUMMARY")
print(f"Shared receivers: {len(receiver_summary):,}")
print(
    "Receivers with multiple senders in the same step:",
    simultaneous["nameDest"].nunique()
)
print(
    "Receiver-step groups with multiple senders:",
    len(simultaneous)
)
print(
    "Maximum senders in one receiver-step group:",
    int(same_step["senders_in_step"].max())
)

print("\nTOP 10 RECEIVERS BY SENDER COUNT")
print(
    receiver_summary.sort_values(
        ["distinct_senders", "active_steps"],
        ascending=False,
    ).head(10).to_string(index=False)
)

print("\nTOP 10 SIMULTANEOUS RECEIVER-STEP GROUPS")
print(
    simultaneous.sort_values(
        "senders_in_step",
        ascending=False,
    ).head(10).to_string(index=False)
)
