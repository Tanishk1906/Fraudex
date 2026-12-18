
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "paysim.csv"

print("=" * 70)
print("FRAUDGRAPH - BALANCE PATTERN INVESTIGATION")
print("=" * 70)

columns = [
    "type",
    "amount",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
]

df = pd.read_csv(DATASET_PATH, usecols=columns)

# Calculate balance differences
df["origin_balance_error"] = (
    df["oldbalanceOrg"]
    - df["amount"]
    - df["newbalanceOrig"]
)

df["destination_balance_error"] = (
    df["oldbalanceDest"]
    + df["amount"]
    - df["newbalanceDest"]
)

# Mark whether each balance equation is inconsistent
df["origin_error"] = (
    df["origin_balance_error"].abs() > 0.01
)

df["destination_error"] = (
    df["destination_balance_error"].abs() > 0.01
)

# 1. Origin balance inconsistencies by transaction type
print("\n1. ORIGIN BALANCE INCONSISTENCIES")
print("-" * 70)

origin_report = df.groupby("type").agg(
    transactions=("isFraud", "size"),
    inconsistent=("origin_error", "sum"),
)

origin_report["error_percentage"] = (
    origin_report["inconsistent"]
    / origin_report["transactions"] * 100
)

print(origin_report.to_string())

# 2. Destination balance inconsistencies
print("\n2. DESTINATION BALANCE INCONSISTENCIES")
print("-" * 70)

destination_report = df.groupby("type").agg(
    transactions=("isFraud", "size"),
    inconsistent=("destination_error", "sum"),
)

destination_report["error_percentage"] = (
    destination_report["inconsistent"]
    / destination_report["transactions"] * 100
)

print(destination_report.to_string())

# 3. Balance inconsistency by fraud label
print("\n3. ORIGIN ERROR BY FRAUD LABEL")
print("-" * 70)

print(
    df.groupby("isFraud")["origin_error"]
    .agg(["count", "sum", "mean"])
    .to_string()
)

print("\n4. DESTINATION ERROR BY FRAUD LABEL")
print("-" * 70)

print(
    df.groupby("isFraud")["destination_error"]
    .agg(["count", "sum", "mean"])
    .to_string()
)

# 5. Fraud distribution by origin balance error
print("\n5. FRAUD RATE BY ORIGIN BALANCE ERROR")
print("-" * 70)

print(
    df.groupby("origin_error")["isFraud"]
    .agg(["count", "sum", "mean"])
    .to_string()
)

# 6. Fraud distribution by destination balance error
print("\n6. FRAUD RATE BY DESTINATION BALANCE ERROR")
print("-" * 70)

print(
    df.groupby("destination_error")["isFraud"]
    .agg(["count", "sum", "mean"])
    .to_string()
)

print("\n" + "=" * 70)
print("BALANCE INVESTIGATION COMPLETED")
print("=" * 70)
