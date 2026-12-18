
from pathlib import Path

import pandas as pd


CANDIDATES_PATH = Path(
    "data/processed/graph/training_bridge_candidates_steps_001_323.csv"
)

SPLITS = {
    "train": Path(
        "data/processed/graph/historical_graph_features_steps_001_323.csv.gz"
    ),
    "validation": Path(
        "data/processed/graph/historical_graph_features_steps_324_378.csv.gz"
    ),
    "test": Path(
        "data/processed/graph/historical_graph_features_steps_379_743.csv.gz"
    ),
}

OUTPUT_PATH = Path(
    "data/processed/graph/bridge_role_transitions.csv"
)

CHUNK_SIZE = 250_000

candidates = pd.read_csv(CANDIDATES_PATH)
candidate_ids = set(candidates["account_id"])

print("Frozen training candidates:", len(candidate_ids))

# Maintain separate incoming and outgoing transaction counts
# for each candidate in each period.
activity = {
    account: {
        split: {
            "incoming": 0,
            "outgoing": 0,
        }
        for split in SPLITS
    }
    for account in candidate_ids
}

for split_name, path in SPLITS.items():

    total_customer_transactions = 0

    for chunk_number, chunk in enumerate(
        pd.read_csv(
            path,
            usecols=["nameOrig", "nameDest"],
            chunksize=CHUNK_SIZE,
        ),
        start=1,
    ):

        customer = chunk[
            ~chunk["nameOrig"].str.startswith("M")
            & ~chunk["nameDest"].str.startswith("M")
        ]

        total_customer_transactions += len(customer)

        sender_counts = (
            customer[
                customer["nameOrig"].isin(candidate_ids)
            ]["nameOrig"]
            .value_counts()
        )

        receiver_counts = (
            customer[
                customer["nameDest"].isin(candidate_ids)
            ]["nameDest"]
            .value_counts()
        )

        for account, count in sender_counts.items():
            activity[account][split_name]["outgoing"] += int(count)

        for account, count in receiver_counts.items():
            activity[account][split_name]["incoming"] += int(count)

        print(
            f"{split_name}: chunk {chunk_number}, "
            f"{total_customer_transactions:,} customer transactions"
        )

    print(
        f"Completed {split_name}: "
        f"{total_customer_transactions:,} customer transactions"
    )

# Build account-level results.
rows = []

for account, periods in activity.items():

    row = {"account_id": account}

    for split_name, counts in periods.items():
        incoming = counts["incoming"]
        outgoing = counts["outgoing"]

        if incoming > 0 and outgoing > 0:
            role = "BOTH"
        elif incoming > 0:
            role = "RECEIVER_ONLY"
        elif outgoing > 0:
            role = "SENDER_ONLY"
        else:
            role = "INACTIVE"

        row[f"{split_name}_incoming_transactions"] = incoming
        row[f"{split_name}_outgoing_transactions"] = outgoing
        row[f"{split_name}_role"] = role

    rows.append(row)

result = pd.DataFrame(rows)

result.to_csv(OUTPUT_PATH, index=False)

print("\n========== BRIDGE ROLE TRANSITIONS ==========")

for split_name in SPLITS:
    print(f"\n{split_name.upper()} roles:")
    print(
        result[f"{split_name}_role"]
        .value_counts()
        .to_string()
    )

print("\nValidation -> Test transitions:")
print(
    pd.crosstab(
        result["validation_role"],
        result["test_role"],
    ).to_string()
)

print("\nSaved:", OUTPUT_PATH)
print("Fraud labels were not used.")
