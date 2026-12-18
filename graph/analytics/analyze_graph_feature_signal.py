
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "graph"
    / "historical_graph_features_steps_300_323.csv.gz"
)

df = pd.read_csv(INPUT_FILE)

features = [
    "sender_previous_outgoing_count",
    "sender_previous_outgoing_amount",
    "sender_previous_incoming_count",
    "receiver_previous_incoming_count",
    "receiver_previous_incoming_amount",
    "receiver_previous_outgoing_count",
]

print("=" * 75)
print("FRAUDEX - GRAPH FEATURE SIGNAL ANALYSIS")
print("=" * 75)

print("\n1. NON-ZERO RATE BY CLASS")
print("-" * 75)

for feature in features:
    print(f"\n{feature}")

    result = df.groupby("isFraud")[feature].agg(
        mean="mean",
        median="median",
        nonzero_rate=lambda x: (x > 0).mean() * 100,
        maximum="max",
    )

    print(result.round(4).to_string())

print("\n2. FRAUD COUNTS BY FEATURE PRESENCE")
print("-" * 75)

for feature in features:
    temp = df.copy()
    temp["has_history"] = temp[feature] > 0

    print(f"\n{feature}")

    result = pd.crosstab(
        temp["has_history"],
        temp["isFraud"],
        margins=True,
    )

    print(result.to_string())

print("\n3. RECEIVER HISTORY FRAUD RATES")
print("-" * 75)

receiver_feature = "receiver_previous_incoming_count"

df["receiver_history_group"] = pd.cut(
    df[receiver_feature],
    bins=[-1, 0, 1, 2, 5, float("inf")],
    labels=["0", "1", "2", "3-5", "6+"],
)

summary = df.groupby(
    "receiver_history_group",
    observed=False,
).agg(
    transactions=("isFraud", "size"),
    frauds=("isFraud", "sum"),
    fraud_rate=("isFraud", "mean"),
)

summary["fraud_rate_percent"] = (
    summary["fraud_rate"] * 100
)

print(summary.round(5).to_string())

print("\nAnalysis completed.")
