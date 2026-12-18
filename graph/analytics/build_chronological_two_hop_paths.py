
from pathlib import Path

import pandas as pd


PROFILE_PATH = Path(
    "data/processed/graph/two_hop_bridge_candidates_steps_324_378.csv"
)

TRANSACTION_PATH = Path(
    "data/processed/graph/historical_graph_features_steps_324_378.csv.gz"
)

OUTPUT_PATH = Path(
    "data/processed/graph/chronological_two_hop_paths_steps_324_378.csv"
)

# Load candidate bridge accounts.
profiles = pd.read_csv(PROFILE_PATH)
bridge_accounts = set(profiles["account_id"])

print("Candidate bridge accounts:", len(bridge_accounts))

# Load only the columns required for structural analysis.
transactions = pd.read_csv(
    TRANSACTION_PATH,
    usecols=["step", "type", "amount", "nameOrig", "nameDest"],
)

# Exclude merchant interactions.
transactions = transactions[
    ~transactions["nameOrig"].str.startswith("M")
    & ~transactions["nameDest"].str.startswith("M")
].copy()

# Preserve original row positions as traceable transaction references.
# These are source-row references, not native transaction IDs.
transactions["source_row"] = transactions.index

transactions["step"] = transactions["step"].astype(int)

# Only incoming transactions to candidate bridges and outgoing
# transactions from candidate bridges are needed.
incoming = transactions[
    transactions["nameDest"].isin(bridge_accounts)
].copy()

outgoing = transactions[
    transactions["nameOrig"].isin(bridge_accounts)
].copy()

# Store prior incoming transactions by bridge account.
# Each record represents A -> C.
prior_incoming = {}

paths = []

# Process complete time steps in chronological order.
for step in sorted(transactions["step"].unique()):

    # Generate paths using ONLY incoming transactions from earlier steps.
    current_outgoing = outgoing[outgoing["step"] == step]

    for row in current_outgoing.itertuples(index=False):

        bridge = row.nameOrig
        earlier_records = prior_incoming.get(bridge, [])

        for earlier in earlier_records:

            # Avoid a path that returns to the original account.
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

    # Update history only AFTER generating paths for this step.
    # This prevents same-step ordering assumptions.
    current_incoming = incoming[incoming["step"] == step]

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
        f"Processed step {step}: "
        f"{len(paths):,} cumulative paths"
    )

# Save the evidence.
result = pd.DataFrame(paths)

if not result.empty:
    result = result.sort_values(
        ["second_step", "bridge_account", "source_account"]
    )

result.to_csv(OUTPUT_PATH, index=False)

print("\n========== TWO-HOP PATH RESULTS ==========")
print("Candidate bridges:", len(bridge_accounts))
print("Chronological two-hop paths:", len(result))
print("Unique bridge accounts in paths:",
      result["bridge_account"].nunique() if not result.empty else 0)
print("Unique source accounts:",
      result["source_account"].nunique() if not result.empty else 0)
print("Unique destination accounts:",
      result["destination_account"].nunique() if not result.empty else 0)

if not result.empty:
    print("\nStep gap distribution:")
    print(result["step_gap"].describe())

    print("\nSample paths:")
    print(result.head(15).to_string(index=False))

print("\nFraud labels were not used.")
print("Saved:", OUTPUT_PATH)
