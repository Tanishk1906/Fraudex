
from pathlib import Path
import json

import networkx as nx
import pandas as pd
from sklearn.model_selection import train_test_split


# --------------------------------------------------
# 1. PROJECT PATHS AND CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

RAW_DATA_PATH = ROOT / "data" / "raw" / "paysim.csv"

OUTPUT_DIR = ROOT / "data" / "processed" / "graph"

GRAPH_OUTPUT_PATH = OUTPUT_DIR / "transaction_graph_50k.graphml"
SUMMARY_OUTPUT_PATH = OUTPUT_DIR / "transaction_graph_summary.json"

SAMPLE_SIZE = 50_000
RANDOM_STATE = 42


# --------------------------------------------------
# 2. LOAD AND VALIDATE DATA
# --------------------------------------------------

def load_data():
    print("\nLoading PaySim dataset...")

    df = pd.read_csv(RAW_DATA_PATH)

    required_columns = [
        "step",
        "type",
        "amount",
        "nameOrig",
        "nameDest",
        "isFraud",
    ]

    missing = set(required_columns) - set(df.columns)

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    if len(df) < SAMPLE_SIZE:
        raise ValueError("Dataset contains fewer than 50,000 rows.")

    print(f"Dataset rows: {len(df):,}")

    return df


# --------------------------------------------------
# 3. CREATE A STRATIFIED SAMPLE
# --------------------------------------------------

def create_sample(df):
    print("\nCreating stratified 50,000-row sample...")

    sample, _ = train_test_split(
        df,
        train_size=SAMPLE_SIZE,
        stratify=df["isFraud"],
        random_state=RANDOM_STATE,
    )

    sample = sample.sort_values("step").reset_index(drop=True)

    print(f"Sample rows: {len(sample):,}")
    print(f"Fraud transactions: {sample['isFraud'].sum():,}")
    print(f"Legitimate transactions: {(sample['isFraud'] == 0).sum():,}")

    return sample


# --------------------------------------------------
# 4. BUILD DIRECTED MULTIGRAPH
# --------------------------------------------------

def build_graph(sample):
    print("\nBuilding NetworkX MultiDiGraph...")

    graph = nx.MultiDiGraph()

    for transaction_id, row in sample.iterrows():

        sender = str(row["nameOrig"])
        receiver = str(row["nameDest"])

        # Account nodes
        if sender not in graph:
            graph.add_node(
                sender,
                account_type="merchant" if sender.startswith("M") else "customer",
            )

        if receiver not in graph:
            graph.add_node(
                receiver,
                account_type="merchant" if receiver.startswith("M") else "customer",
            )

        # Every transaction is a separate directed edge.
        graph.add_edge(
            sender,
            receiver,
            key=f"txn_{transaction_id}",
            transaction_id=int(transaction_id),
            step=int(row["step"]),
            amount=float(row["amount"]),
            transaction_type=str(row["type"]),
            is_fraud=int(row["isFraud"]),
        )

    print("Graph construction completed.")

    return graph


# --------------------------------------------------
# 5. VALIDATE GRAPH
# --------------------------------------------------

def validate_graph(graph, sample):
    print("\nValidating graph...")

    expected_edges = len(sample)
    actual_edges = graph.number_of_edges()

    expected_frauds = int(sample["isFraud"].sum())

    actual_frauds = sum(
        data["is_fraud"]
        for _, _, _, data in graph.edges(keys=True, data=True)
    )

    assert actual_edges == expected_edges, "Edge count mismatch!"

    assert actual_frauds == expected_frauds, "Fraud edge count mismatch!"

    assert isinstance(graph, nx.MultiDiGraph)

    print("Edge count check: PASSED")
    print("Fraud edge count check: PASSED")
    print("Graph type check: PASSED")


# --------------------------------------------------
# 6. CALCULATE GRAPH STATISTICS
# --------------------------------------------------

def calculate_statistics(graph, sample):
    print("\nCalculating graph statistics...")

    undirected_graph = graph.to_undirected()

    components = list(nx.connected_components(undirected_graph))

    largest_component = max(
        (len(component) for component in components),
        default=0,
    )

    fraud_edges = sum(
        data["is_fraud"]
        for _, _, _, data in graph.edges(keys=True, data=True)
    )

    stats = {
        "graph_type": "MultiDiGraph",
        "transactions": graph.number_of_edges(),
        "unique_accounts": graph.number_of_nodes(),
        "fraud_transactions": fraud_edges,
        "legitimate_transactions": (
            graph.number_of_edges() - fraud_edges
        ),
        "connected_components": len(components),
        "largest_component_nodes": largest_component,
        "self_loops": nx.number_of_selfloops(graph),
        "average_in_degree": (
            sum(dict(graph.in_degree()).values())
            / graph.number_of_nodes()
            if graph.number_of_nodes() else 0
        ),
        "average_out_degree": (
            sum(dict(graph.out_degree()).values())
            / graph.number_of_nodes()
            if graph.number_of_nodes() else 0
        ),
    }

    return stats


# --------------------------------------------------
# 7. SAVE GRAPH AND SUMMARY
# --------------------------------------------------

def save_outputs(graph, stats):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("\nSaving graph...")

    nx.write_graphml(graph, GRAPH_OUTPUT_PATH)

    with open(SUMMARY_OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(stats, file, indent=4)

    print(f"Graph saved: {GRAPH_OUTPUT_PATH}")
    print(f"Summary saved: {SUMMARY_OUTPUT_PATH}")


# --------------------------------------------------
# 8. MAIN EXECUTION
# --------------------------------------------------

def main():
    print("=" * 75)
    print("FRAUDEX - TRANSACTION GRAPH CONSTRUCTION")
    print("=" * 75)

    df = load_data()

    sample = create_sample(df)

    graph = build_graph(sample)

    validate_graph(graph, sample)

    stats = calculate_statistics(graph, sample)

    save_outputs(graph, stats)

    print("\n" + "=" * 75)
    print("GRAPH SUMMARY")
    print("=" * 75)

    for key, value in stats.items():
        print(f"{key}: {value}")

    print("\nTransaction graph construction completed successfully.")


if __name__ == "__main__":
    main()
