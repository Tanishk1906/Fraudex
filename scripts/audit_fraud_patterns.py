
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "paysim.csv"

print("=" * 65)
print("FRAUDGRAPH - FRAUD PATTERN AND LEAKAGE AUDIT")
print("=" * 65)

# Read only the columns required for this audit
columns = [
    "step",
    "type",
    "amount",
    "nameOrig",
    "nameDest",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
    "isFlaggedFraud",
]

df = pd.read_csv(DATASET_PATH, usecols=columns)

# 1. Fraud distribution by transaction type
print("\n1. FRAUD BY TRANSACTION TYPE")
print("-" * 65)

fraud_by_type = pd.crosstab(
    df["type"],
    df["isFraud"],
    margins=True
)

print(fraud_by_type)

# 2. Fraud rate by transaction type
print("\n2. FRAUD RATE BY TRANSACTION TYPE")
print("-" * 65)

fraud_rate = (
    df.groupby("type")["isFraud"]
    .agg(["count", "sum", "mean"])
)

fraud_rate["fraud_percentage"] = fraud_rate["mean"] * 100

print(fraud_rate.to_string())

# 3. Existing flag versus actual fraud
print("\n3. EXISTING FLAG AUDIT")
print("-" * 65)

flag_audit = pd.crosstab(
    df["isFlaggedFraud"],
    df["isFraud"],
    margins=True
)

print(flag_audit)

print(
    "\nFlagged transactions:",
    int(df["isFlaggedFraud"].sum())
)

# 4. Fraud amount statistics
print("\n4. FRAUD AMOUNT STATISTICS")
print("-" * 65)

fraud_amounts = df.loc[df["isFraud"] == 1, "amount"]

print(fraud_amounts.describe())

# 5. Balance inconsistencies
print("\n5. BALANCE CHANGE AUDIT")
print("-" * 65)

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

print(
    "Origin balance error - nonzero:",
    int((df["origin_balance_error"].abs() > 0.01).sum())
)

print(
    "Destination balance error - nonzero:",
    int((df["destination_balance_error"].abs() > 0.01).sum())
)

# 6. Account graph statistics
print("\n6. ACCOUNT GRAPH STATISTICS")
print("-" * 65)

unique_senders = df["nameOrig"].nunique()
unique_receivers = df["nameDest"].nunique()

all_accounts = pd.concat(
    [df["nameOrig"], df["nameDest"]],
    ignore_index=True
).nunique()

print(f"Unique sender accounts: {unique_senders:,}")
print(f"Unique receiver accounts: {unique_receivers:,}")
print(f"Unique accounts overall: {all_accounts:,}")

print(
    "Self-transactions:",
    int((df["nameOrig"] == df["nameDest"]).sum())
)

# 7. Check time ordering
print("\n7. TEMPORAL AUDIT")
print("-" * 65)

print("Minimum step:", df["step"].min())
print("Maximum step:", df["step"].max())
print("Unique steps:", df["step"].nunique())

# 8. Duplicate records
print("\n8. DUPLICATE AUDIT")
print("-" * 65)

print("Exact duplicate rows:", int(df.duplicated().sum()))

print("\n" + "=" * 65)
print("FRAUD PATTERN AUDIT COMPLETED")
print("=" * 65)
