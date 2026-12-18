
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
GRAPH = DATA / "graph"

CHECKS = [
    (
        "TRAIN",
        DATA / "train.csv.gz",
        GRAPH / "historical_graph_features_steps_001_323.csv.gz",
        4_463_587,
    ),
    (
        "VALIDATION",
        DATA / "validation.csv.gz",
        GRAPH / "historical_graph_features_steps_324_378.csv.gz",
        980_416,
    ),
]

KEY_COLUMNS = ["step", "type", "amount", "isFraud"]


def verify(name, tabular_path, graph_path, expected_rows):
    print(f"\nChecking {name} alignment...")

    if not tabular_path.exists():
        raise FileNotFoundError(tabular_path)

    if not graph_path.exists():
        raise FileNotFoundError(graph_path)

    tabular = pd.read_csv(
        tabular_path,
        usecols=KEY_COLUMNS,
    )

    graph = pd.read_csv(
        graph_path,
        usecols=KEY_COLUMNS,
    )

    assert len(tabular) == expected_rows, (
        f"{name}: unexpected tabular row count"
    )
    assert len(graph) == expected_rows, (
        f"{name}: unexpected graph row count"
    )

    pd.testing.assert_frame_equal(
        tabular.reset_index(drop=True),
        graph.reset_index(drop=True),
        check_dtype=False,
        check_exact=True,
    )

    print(f"{name}: {expected_rows:,} rows")
    print("Transaction order and key columns: MATCH")


def main():
    print("=" * 65)
    print("FRAUDEX - GRAPH FEATURE ROW ALIGNMENT")
    print("=" * 65)

    for check in CHECKS:
        verify(*check)

    print("\nALL ALIGNMENT CHECKS PASSED.")


if __name__ == "__main__":
    main()
