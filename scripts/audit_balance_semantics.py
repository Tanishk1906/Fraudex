
from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "paysim.csv"

columns = [
    "type",
    "amount",
    "nameOrig",
    "nameDest",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
]

print("=" * 70)
print("FRAUDGRAPH - TRANSACTION-SPECIFIC BALANCE AUDIT")
print("=" * 70)

df = pd.read_csv(DATASET_PATH, usecols=columns)

# Identify account categories
df["origin_prefix"] = df["nameOrig"].str[0]
df["destination_prefix"] = df["nameDest"].str[0]

# Calculate actual balance movement
df["origin_change"] = (
    df["newbalanceOrig"] - df["oldbalanceOrg"]
)

df["destination_change"] = (
    df["newbalanceDest"] - df["oldbalanceDest"]
)

# Expected origin movement:
# CASH_IN credits the origin; other listed types debit it.
df["expected_origin_change"] = np.where(
    df["type"] == "CASH_IN",
    df["amount"],
    -df["amount"],
)

df["origin_residual"] = (
    df["origin_change"] - df["expected_origin_change"]
)

df["origin_consistent"] = (
    df["origin_residual"].abs() <= 0.01
)

# Show origin consistency by type
print("\n1. ORIGIN BALANCE CONSISTENCY BY TYPE")
print("-" * 70)

origin_report = df.groupby("type").agg(
    transactions=("isFraud", "size"),
    consistent=("origin_consistent", "sum"),
)

origin_report["consistent_percentage"] = (
    origin_report["consistent"] /
    origin_report["transactions"] * 100
)

print(origin_report.to_string())

# Account prefixes
print("\n2. ACCOUNT PREFIX DISTRIBUTION")
print("-" * 70)

print("\nOrigin account prefixes:")
print(df["origin_prefix"].value_counts().to_string())

print("\nDestination account prefixes:")
print(df["destination_prefix"].value_counts().to_string())

# Destination movement by transaction type and account category
print("\n3. DESTINATION BALANCE MOVEMENT")
print("-" * 70)

destination_report = df.groupby(
    ["type", "destination_prefix"]
).agg(
    transactions=("isFraud", "size"),
    mean_balance_change=("destination_change", "mean"),
    median_balance_change=("destination_change", "median"),
)

print(destination_report.to_string())

# Origin consistency and fraud distribution
print("\n4. ORIGIN CONSISTENCY BY FRAUD LABEL")
print("-" * 70)

print(
    df.groupby(["isFraud", "origin_consistent"])
    .size()
    .unstack(fill_value=0)
    .to_string()
)

print("\n5. FRAUD RATE BY ORIGIN CONSISTENCY")
print("-" * 70)

print(
    df.groupby("origin_consistent")["isFraud"]
    .agg(["count", "sum", "mean"])
    .to_string()
)

print("\n" + "=" * 70)
print("BALANCE SEMANTICS AUDIT COMPLETED")
print("=" * 70)
