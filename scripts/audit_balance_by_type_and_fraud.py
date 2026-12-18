
from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "paysim.csv"

columns = [
    "type",
    "nameDest",
    "amount",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
]

print("=" * 75)
print("FRAUDGRAPH - BALANCE ANALYSIS BY TYPE AND FRAUD LABEL")
print("=" * 75)

df = pd.read_csv(DATASET_PATH, usecols=columns)

# --------------------------------------------------
# 1. Calculate origin balance consistency
# --------------------------------------------------

df["origin_change"] = (
    df["newbalanceOrig"] - df["oldbalanceOrg"]
)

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

# --------------------------------------------------
# 2. Fraud rate by transaction type
# --------------------------------------------------

print("\n1. FRAUD DISTRIBUTION BY TRANSACTION TYPE")
print("-" * 75)

type_report = df.groupby("type").agg(
    transactions=("isFraud", "size"),
    frauds=("isFraud", "sum"),
)

type_report["fraud_rate_percent"] = (
    type_report["frauds"] / type_report["transactions"] * 100
)

print(type_report.to_string())

# --------------------------------------------------
# 3. Origin consistency by type AND fraud label
# --------------------------------------------------

print("\n2. ORIGIN CONSISTENCY BY TYPE AND FRAUD LABEL")
print("-" * 75)

origin_report = df.groupby(
    ["type", "isFraud"]
).agg(
    transactions=("isFraud", "size"),
    consistent_transactions=("origin_consistent", "sum"),
)

origin_report["consistent_percentage"] = (
    origin_report["consistent_transactions"]
    / origin_report["transactions"] * 100
)

print(origin_report.to_string())

# --------------------------------------------------
# 4. Fraud rate within each type and consistency group
# --------------------------------------------------

print("\n3. FRAUD RATE BY TYPE AND ORIGIN CONSISTENCY")
print("-" * 75)

fraud_report = df.groupby(
    ["type", "origin_consistent"]
).agg(
    transactions=("isFraud", "size"),
    frauds=("isFraud", "sum"),
)

fraud_report["fraud_rate_percent"] = (
    fraud_report["frauds"] /
    fraud_report["transactions"] * 100
)

print(fraud_report.to_string())

# --------------------------------------------------
# 5. Destination balance movement
# --------------------------------------------------

df["destination_prefix"] = df["nameDest"].str[0]

df["destination_change"] = (
    df["newbalanceDest"] - df["oldbalanceDest"]
)

df["destination_unchanged"] = (
    df["destination_change"].abs() <= 0.01
)

print("\n4. DESTINATION BALANCE MOVEMENT BY TYPE AND FRAUD")
print("-" * 75)

destination_report = df.groupby(
    ["type", "destination_prefix", "isFraud"]
).agg(
    transactions=("isFraud", "size"),
    mean_change=("destination_change", "mean"),
    median_change=("destination_change", "median"),
    unchanged_transactions=("destination_unchanged", "sum"),
)

destination_report["unchanged_percentage"] = (
    destination_report["unchanged_transactions"]
    / destination_report["transactions"] * 100
)

print(destination_report.to_string())

print("\n" + "=" * 75)
print("TYPE-WISE BALANCE AUDIT COMPLETED")
print("=" * 75)
