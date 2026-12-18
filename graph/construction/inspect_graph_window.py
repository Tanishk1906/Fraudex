
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = ROOT / "data" / "raw" / "paysim.csv"

START_STEP = 300
END_STEP = 323

print("=" * 70)
print("FRAUDEX - CHRONOLOGICAL GRAPH WINDOW AUDIT")
print("=" * 70)

df = pd.read_csv(
    DATA_PATH,
    usecols=[
        "step",
        "nameOrig",
        "nameDest",
        "isFraud",
        "type",
        "amount",
    ],
)

window = df[
    df["step"].between(START_STEP, END_STEP)
].copy()

all_accounts = pd.concat(
    [window["nameOrig"], window["nameDest"]],
    ignore_index=True,
)

print(f"\nStep range: {START_STEP}–{END_STEP}")
print(f"Transactions: {len(window):,}")
print(f"Fraud transactions: {window['isFraud'].sum():,}")
print(f"Fraud prevalence: {window['isFraud'].mean():.6%}")

print(f"\nUnique sender accounts: {window['nameOrig'].nunique():,}")
print(f"Unique receiver accounts: {window['nameDest'].nunique():,}")
print(f"Unique accounts overall: {all_accounts.nunique():,}")

print("\nACCOUNT REUSE")
print("-" * 50)

sender_counts = window["nameOrig"].value_counts()
receiver_counts = window["nameDest"].value_counts()

print(
    "Senders appearing more than once:",
    int((sender_counts > 1).sum()),
)

print(
    "Receivers appearing more than once:",
    int((receiver_counts > 1).sum()),
)

print(
    "Accounts appearing as both sender and receiver:",
    len(set(window["nameOrig"]) & set(window["nameDest"])),
)

print("\nTRANSACTION TYPES")
print(window["type"].value_counts().to_string())

print("\nSTEP DISTRIBUTION")
print(
    window.groupby("step").size().describe().to_string()
)

print("\nChronological window audit completed.")
