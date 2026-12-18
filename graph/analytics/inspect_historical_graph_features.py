
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "graph"
   / "historical_graph_features_steps_001_323.csv.gz"
)

df = pd.read_csv(INPUT_FILE)

feature_columns = [
    col for col in df.columns
    if col.endswith((
        "_count",
        "_amount",
        "_counterparties",
        "_senders",
        "_receivers",
    ))
]

print("=" * 75)
print("FRAUDEX - HISTORICAL GRAPH FEATURE INSPECTION")
print("=" * 75)

print(f"\nDataset shape: {df.shape}")
print(f"Historical graph features found: {len(feature_columns)}")

print("\n1. FEATURE DISTRIBUTIONS")
print("-" * 75)

print(
    df[feature_columns]
    .describe(percentiles=[0.50, 0.75, 0.90, 0.95, 0.99])
    .T
    .round(3)
    .to_string()
)

print("\n2. ZERO-VALUE ANALYSIS")
print("-" * 75)

zero_percent = (
    (df[feature_columns] == 0).mean() * 100
).round(2)

print(
    pd.DataFrame({
        "zero_percentage": zero_percent,
        "non_zero_percentage": (100 - zero_percent).round(2),
    }).to_string()
)

print("\n3. FRAUD VS LEGITIMATE TRANSACTIONS")
print("-" * 75)

comparison = df.groupby("isFraud")[feature_columns].mean().T

comparison.columns = ["Legitimate_mean", "Fraud_mean"]

comparison["Fraud_to_Legitimate_ratio"] = (
    comparison["Fraud_mean"]
    / comparison["Legitimate_mean"].replace(0, float("nan"))
)

print(comparison.round(3).to_string())

print("\n4. FEATURE VARIATION CHECK")
print("-" * 75)

for col in feature_columns:
    print(
        f"{col}: "
        f"unique_values={df[col].nunique()}, "
        f"std={df[col].std():.4f}"
    )

print("\nInspection completed.")
