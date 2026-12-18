
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "paysim.csv"


print("=" * 75)
print("FRAUDEX - TEMPORAL STRUCTURE AUDIT")
print("=" * 75)

# Load only the columns needed for this audit.
df = pd.read_csv(
    DATASET_PATH,
    usecols=["step", "isFraud"],
)

print(f"\nTotal transactions: {len(df):,}")
print(f"Minimum step: {df['step'].min()}")
print(f"Maximum step: {df['step'].max()}")
print(f"Unique time steps: {df['step'].nunique():,}")

# Check whether transactions are already chronologically ordered.
print("\n1. ORIGINAL DATA ORDER")
print("-" * 75)

print(
    "Already sorted by step:",
    df["step"].is_monotonic_increasing,
)

# Aggregate transactions by time step.
step_counts = (
    df.groupby("step")
    .agg(
        transactions=("isFraud", "size"),
        frauds=("isFraud", "sum"),
    )
    .sort_index()
)

step_counts["fraud_rate_percent"] = (
    step_counts["frauds"]
    / step_counts["transactions"]
    * 100
)

# Determine chronological boundaries while keeping
# every transaction from a particular step together.
cumulative_transactions = step_counts["transactions"].cumsum()

total_transactions = len(df)

train_target = total_transactions * 0.70
validation_target = total_transactions * 0.85

train_end_step = int(
    cumulative_transactions[
        cumulative_transactions >= train_target
    ].index[0]
)

validation_end_step = int(
    cumulative_transactions[
        cumulative_transactions >= validation_target
    ].index[0]
)

print("\n2. PROPOSED CHRONOLOGICAL SPLIT")
print("-" * 75)

print(f"Training:   step <= {train_end_step}")
print(
    f"Validation: {train_end_step} < step <= "
    f"{validation_end_step}"
)
print(f"Testing:    step > {validation_end_step}")

# Report the actual distribution after assigning whole steps.
df["dataset_split"] = "test"

df.loc[
    df["step"] <= train_end_step,
    "dataset_split",
] = "train"

df.loc[
    (df["step"] > train_end_step)
    & (df["step"] <= validation_end_step),
    "dataset_split",
] = "validation"

split_report = (
    df.groupby("dataset_split")
    .agg(
        transactions=("isFraud", "size"),
        frauds=("isFraud", "sum"),
    )
)

split_report["fraud_rate_percent"] = (
    split_report["frauds"]
    / split_report["transactions"]
    * 100
)

split_report["transaction_percentage"] = (
    split_report["transactions"]
    / total_transactions
    * 100
)

print("\n3. SPLIT DISTRIBUTION")
print("-" * 75)
print(split_report.to_string())

print("\n4. FRAUD DISTRIBUTION OVER TIME")
print("-" * 75)

print("\nFirst 10 time steps:")
print(step_counts.head(10).to_string())

print("\nLast 10 time steps:")
print(step_counts.tail(10).to_string())

print("\n" + "=" * 75)
print("TEMPORAL STRUCTURE AUDIT COMPLETED")
print("=" * 75)
