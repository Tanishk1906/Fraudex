
from pathlib import Path

import pandas as pd


CANDIDATES_PATH = Path(
    "data/processed/graph/training_bridge_candidates_steps_001_323.csv"
)

VALIDATION_PATH = Path(
    "data/processed/graph/historical_graph_features_steps_324_378.csv.gz"
)

OUTPUT_PATH = Path(
    "data/processed/graph/"
    "train_selected_validation_two_hop_paths.csv"
)

# Freeze candidates discovered using training data only.
candidates = pd.read_csv(CANDIDATES_PATH)
bridge_accounts = set(candidates["account_id"])

print("Frozen training bridge candidates:", len(bridge_accounts))

# Load validation transaction data without fraud labels.
transactions = pd.read_csv(
    VALIDATION_PATH,
    usecols=["step", "type", "amount", "nameOrig", "nameDest"],
)

# Preserve original row numbers for later post-hoc evaluation.
transactions["source_row"] = transactions.index
transactions["step"] = transactions["step"].astype(int)

# Exclude merchant interactions.
transactions = transactions[
    ~transactions["nameOrig"].str.startswith("M")
    & ~transactions["nameDest"].str.startswith("M")
].copy()

# Retain only transactions touching a frozen bridge.
incoming = transactions[
    transactions["nameDest"].isin(bridge_accounts)
].copy()

outgoing = transactions[
    transactions["nameOrig"].isin(bridge_accounts)
].copy()

# Group incoming and outgoing transactions by complete time step.
incoming_by_step = {
    int(step): group
    for step, group in incoming.groupby("step", sort=True)
}

outgoing_by_step = {
    int(step): group
    for step, group in outgoing.groupby("step", sort=True)
}

all_steps = sorted(transactions["step"].unique())

# Prior incoming transactions, indexed by bridge account.
prior_incoming = {}
paths = []

for step in all_steps:

    # First, create paths using only activity from earlier steps.
    current_outgoing = outgoing_by_step.get(step)

    if current_outgoing is not None:

        for row in current_outgoing.itertuples(index=False):

            bridge = row.nameOrig

            for earlier in prior_incoming.get(bridge, []):

                # Avoid cycles that immediately return to the source.
                if earlier["sender"] == row.nameDest:
                    continue

                paths.append({
                    "source_account": earlier["sender"],
                    "bridge_account": bridge,
                    "destination_account": row.nameDest,

                    "first_step": earlier["step"],
                    "second_step": int(row.step),
                    "step_gap": int(row.step) - earlier["step"],

                    "first_amount": earlier["amount"],
                    "second_amount": float(row.amount),

                    "first_type": earlier["type"],
                    "second_type": row.type,

                    "first_source_row": earlier["source_row"],
                    "second_source_row": int(row.source_row),
                })

    # Only after path generation, update history with this step's
    # incoming transactions. This excludes same-step paths.
    current_incoming = incoming_by_step.get(step)

    if current_incoming is not None:

        for row in current_incoming.itertuples(index=False):

            bridge = row.nameDest

            prior_incoming.setdefault(bridge, []).append({
                "sender": row.nameOrig,
                "step": int(row.step),
                "amount": float(row.amount),
                "type": row.type,
                "source_row": int(row.source_row),
            })

    print(
        f"Processed validation step {step}: "
        f"{len(paths):,} cumulative paths"
    )

result = pd.DataFrame(paths)

if not result.empty:
    result = result.sort_values(
        ["second_step", "bridge_account", "source_account"]
    )

result.to_csv(OUTPUT_PATH, index=False)

print("\n========== TRAIN-SELECTED VALIDATION PATHS ==========")
print("Frozen training candidates:", len(bridge_accounts))
print("Validation customer transactions:", len(transactions))
print("Validation paths:", len(result))

if not result.empty:
    print("Unique bridge accounts in paths:",
          result["bridge_account"].nunique())
    print("Unique source accounts:",
          result["source_account"].nunique())
    print("Unique destination accounts:",
          result["destination_account"].nunique())

    print("\nStep gap distribution:")
    print(result["step_gap"].describe())

    print("\nSample paths:")
    print(result.head(15).to_string(index=False))

print("\nFraud labels were not loaded or used.")
print("Saved:", OUTPUT_PATH)
