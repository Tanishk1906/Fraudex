
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = ROOT / "data" / "raw" / "paysim.csv"

START_STEP = 300
END_STEP = 323

print("=" * 75)
print("FRAUDEX - ACCOUNT ACTIVITY AND RECEIVER HUB ANALYSIS")
print("=" * 75)

df = pd.read_csv(
    DATA_PATH,
    usecols=[
        "step",
        "nameOrig",
        "nameDest",
        "amount",
        "type",
        "isFraud",
    ],
)

window = df[
    df["step"].between(START_STEP, END_STEP)
].copy()

# --------------------------------------------------
# 1. RECEIVER ACTIVITY
# --------------------------------------------------

receiver_stats = (
    window.groupby("nameDest")
    .agg(
        incoming_transactions=("nameDest", "size"),
        unique_senders=("nameOrig", "nunique"),
        total_amount_received=("amount", "sum"),
        fraud_transactions=("isFraud", "sum"),
    )
    .sort_values("incoming_transactions", ascending=False)
)

print("\nTOP 15 RECEIVER ACCOUNTS")
print("-" * 75)

print(
    receiver_stats.head(15).to_string(
        float_format=lambda x: f"{x:,.2f}"
    )
)

# --------------------------------------------------
# 2. SENDER ACTIVITY
# --------------------------------------------------

sender_stats = (
    window.groupby("nameOrig")
    .agg(
        outgoing_transactions=("nameOrig", "size"),
        unique_receivers=("nameDest", "nunique"),
        total_amount_sent=("amount", "sum"),
        fraud_transactions=("isFraud", "sum"),
    )
    .sort_values("outgoing_transactions", ascending=False)
)

print("\nTOP 15 SENDER ACCOUNTS")
print("-" * 75)

print(
    sender_stats.head(15).to_string(
        float_format=lambda x: f"{x:,.2f}"
    )
)

# --------------------------------------------------
# 3. RECEIVER ROLE ANALYSIS
# --------------------------------------------------

window["receiver_category"] = window["nameDest"].str.startswith("M").map(
    {True: "Merchant", False: "Customer"}
)

print("\nRECEIVER CATEGORY ANALYSIS")
print("-" * 75)

print(
    window.groupby("receiver_category").agg(
        transactions=("nameDest", "size"),
        unique_receivers=("nameDest", "nunique"),
        fraud_transactions=("isFraud", "sum"),
        total_amount=("amount", "sum"),
    ).to_string()
)

# --------------------------------------------------
# 4. RECEIVER DEGREE DISTRIBUTION
# --------------------------------------------------

print("\nRECEIVER ACTIVITY DISTRIBUTION")
print("-" * 75)

print(
    receiver_stats["incoming_transactions"]
    .describe(percentiles=[0.50, 0.75, 0.90, 0.95, 0.99])
    .to_string()
)

# --------------------------------------------------
# 5. SAVE RESULTS
# --------------------------------------------------

OUTPUT_DIR = ROOT / "data" / "processed" / "graph"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

receiver_stats.to_csv(
    OUTPUT_DIR / "receiver_activity_profile.csv"
)

sender_stats.to_csv(
    OUTPUT_DIR / "sender_activity_profile.csv"
)

print("\nSaved:")
print(OUTPUT_DIR / "receiver_activity_profile.csv")
print(OUTPUT_DIR / "sender_activity_profile.csv")

print("\nAccount activity analysis completed.")
