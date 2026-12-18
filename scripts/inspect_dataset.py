
from pathlib import Path
from collections import Counter

import pandas as pd

# Locate the dataset
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "paysim.csv"

if not DATASET_PATH.exists():
    raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

print("=" * 60)
print("FRAUDGRAPH - PAYSIM DATASET INSPECTION")
print("=" * 60)

# 1. Inspect column names
columns = pd.read_csv(DATASET_PATH, nrows=0).columns.tolist()

print("\n1. DATASET COLUMNS")
print("-" * 60)

for column in columns:
    print(column)

# 2. Display first five transactions
sample = pd.read_csv(DATASET_PATH, nrows=5)

print("\n2. FIRST FIVE TRANSACTIONS")
print("-" * 60)
print(sample.to_string(index=False))

# 3. Process dataset in chunks
print("\n3. PROCESSING DATASET...")
print("-" * 60)

total_rows = 0
missing_values = Counter()
fraud_counts = Counter()
transaction_types = Counter()

min_amount = float("inf")
max_amount = float("-inf")
min_step = float("inf")
max_step = float("-inf")

for chunk in pd.read_csv(DATASET_PATH, chunksize=250_000):

    total_rows += len(chunk)

    # Count missing values
    missing_values.update(chunk.isna().sum().to_dict())

    # Count fraud and non-fraud transactions
    fraud_counts.update(
        chunk["isFraud"].value_counts(dropna=False).to_dict()
    )

    # Count transaction types
    transaction_types.update(
        chunk["type"].value_counts(dropna=False).to_dict()
    )

    # Track amount and timestamp ranges
    min_amount = min(min_amount, chunk["amount"].min())
    max_amount = max(max_amount, chunk["amount"].max())

    min_step = min(min_step, chunk["step"].min())
    max_step = max(max_step, chunk["step"].max())

# 4. Print dataset statistics
print("\n4. DATASET SIZE")
print("-" * 60)
print(f"Total transactions: {total_rows:,}")
print(f"Total columns: {len(columns)}")

print("\n5. MISSING VALUES")
print("-" * 60)

for column in columns:
    print(f"{column}: {missing_values[column]:,}")

print("\n6. FRAUD DISTRIBUTION")
print("-" * 60)

fraud_total = fraud_counts.get(1, 0)
non_fraud_total = fraud_counts.get(0, 0)

print(f"Fraudulent transactions: {fraud_total:,}")
print(f"Legitimate transactions: {non_fraud_total:,}")

if total_rows:
    print(f"Fraud percentage: {fraud_total / total_rows * 100:.4f}%")

print("\n7. TRANSACTION TYPES")
print("-" * 60)

for transaction_type, count in transaction_types.items():
    print(f"{transaction_type}: {count:,}")

print("\n8. NUMERIC RANGES")
print("-" * 60)
print(f"Minimum amount: {min_amount:,.2f}")
print(f"Maximum amount: {max_amount:,.2f}")
print(f"Minimum step: {min_step}")
print(f"Maximum step: {max_step}")

print("\n" + "=" * 60)
print("DATASET INSPECTION COMPLETED")
print("=" * 60)
