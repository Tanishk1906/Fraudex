
from pathlib import Path

import pandas as pd


TRANSACTION_PATH = Path(
    "data/processed/graph/historical_graph_features_steps_324_378.csv.gz"
)

PATHS_PATH = Path(
    "data/processed/graph/chronological_two_hop_paths_steps_324_378.csv"
)

OUTPUT_PATH = Path(
    "data/processed/graph/two_hop_path_evaluation.csv"
)

# Load labels separately, after the structural paths already exist.
transactions = pd.read_csv(
    TRANSACTION_PATH,
    usecols=[
        "type",
        "nameOrig",
        "nameDest",
        "isFraud",
    ],
)

# Apply exactly the same customer-to-customer filter used
# during path construction. Preserve original row indices.
customer_transactions = transactions[
    ~transactions["nameOrig"].str.startswith("M")
    & ~transactions["nameDest"].str.startswith("M")
].copy()

# Load previously generated paths.
paths = pd.read_csv(PATHS_PATH)

if paths.empty:
    raise ValueError("No paths found. Cannot evaluate an empty path file.")

# Map each path edge to its original transaction fraud label.
fraud_lookup = customer_transactions["isFraud"]

paths["first_edge_is_fraud"] = (
    paths["first_source_row"].map(fraud_lookup)
)

paths["second_edge_is_fraud"] = (
    paths["second_source_row"].map(fraud_lookup)
)

if (
    paths["first_edge_is_fraud"].isna().any()
    or paths["second_edge_is_fraud"].isna().any()
):
    raise ValueError(
        "Some path transaction references could not be matched to labels."
    )

paths["path_contains_fraud"] = (
    (paths["first_edge_is_fraud"] == 1)
    | (paths["second_edge_is_fraud"] == 1)
)

# Unique transaction references: a second edge can participate
# in multiple paths through the same bridge.
unique_edge_ids = set(paths["first_source_row"]) | set(
    paths["second_source_row"]
)

unique_edge_labels = fraud_lookup.loc[
    sorted(unique_edge_ids)
]

total_customer_transactions = len(customer_transactions)
total_customer_frauds = int(
    customer_transactions["isFraud"].sum()
)

path_edge_count = len(paths) * 2
path_edge_frauds = int(
    paths["first_edge_is_fraud"].sum()
    + paths["second_edge_is_fraud"].sum()
)

unique_path_edge_count = len(unique_edge_ids)
unique_path_edge_frauds = int(unique_edge_labels.sum())

print("\n========== TWO-HOP FRAUD EVALUATION ==========")

print("\nValidation customer-to-customer baseline:")
print("Transactions:", total_customer_transactions)
print("Fraud transactions:", total_customer_frauds)
print(
    "Fraud rate:",
    round(
        total_customer_frauds / total_customer_transactions * 100,
        6,
    ),
    "%",
)

print("\nPath-level results:")
print("Chronological paths:", len(paths))
print(
    "Paths containing at least one fraud edge:",
    int(paths["path_contains_fraud"].sum()),
)
print(
    "Path fraud association rate:",
    round(paths["path_contains_fraud"].mean() * 100, 4),
    "%",
)

print("\nPath-edge results (repeated edges counted per path):")
print("Total path edges:", path_edge_count)
print("Fraud path edges:", path_edge_frauds)
print(
    "Fraud rate:",
    round(path_edge_frauds / path_edge_count * 100, 4),
    "%",
)

print("\nUnique transaction-edge results:")
print("Unique transactions in paths:", unique_path_edge_count)
print("Unique fraud transactions in paths:", unique_path_edge_frauds)
print(
    "Fraud rate:",
    round(
        unique_path_edge_frauds / unique_path_edge_count * 100,
        4,
    ),
    "%",
)

print("\nFraud-edge breakdown:")
print(
    "First edges:",
    int(paths["first_edge_is_fraud"].sum()),
    "/",
    len(paths),
)
print(
    "Second edges:",
    int(paths["second_edge_is_fraud"].sum()),
    "/",
    len(paths),
)

paths.to_csv(OUTPUT_PATH, index=False)

print("\nSaved evaluation:", OUTPUT_PATH)
print("Fraud labels were used only for post-hoc evaluation.")
