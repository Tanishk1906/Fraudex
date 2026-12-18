
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.metrics import (
    average_precision_score,
    precision_score,
    recall_score,
    f1_score,
)

ROOT = Path(__file__).resolve().parents[2]

PREDICTIONS_PATH = (
    ROOT / "ml" / "evaluation" / "results"
    / "xgboost_final_test_predictions.csv"
)

TEST_PATH = ROOT / "data" / "processed" / "test.csv.gz"

RESULTS_DIR = ROOT / "ml" / "evaluation" / "results"


def calculate_metrics(group):
    y_true = group["actual"]
    y_pred = group["predicted_fraud"]
    scores = group["fraud_probability"]

    return pd.Series({
        "transactions": len(group),
        "frauds": int(y_true.sum()),
        "fraud_rate": y_true.mean(),
        "average_precision": (
            average_precision_score(y_true, scores)
            if y_true.nunique() > 1 else np.nan
        ),
        "precision": precision_score(
            y_true, y_pred, zero_division=0
        ),
        "recall": recall_score(
            y_true, y_pred, zero_division=0
        ),
        "f1": f1_score(
            y_true, y_pred, zero_division=0
        ),
        "false_positives": int(
            ((y_true == 0) & (y_pred == 1)).sum()
        ),
        "false_negatives": int(
            ((y_true == 1) & (y_pred == 0)).sum()
        ),
    })


def main():
    print("=" * 75)
    print("FRAUDEX - TEMPORAL TEST ERROR ANALYSIS")
    print("=" * 75)

    predictions = pd.read_csv(PREDICTIONS_PATH)
    test = pd.read_csv(TEST_PATH, usecols=["step"])

    if len(predictions) != len(test):
        raise ValueError("Prediction and test row counts do not match.")

    if not np.array_equal(
        predictions["step"].to_numpy(),
        test["step"].to_numpy()
    ):
        raise ValueError("Test row order does not match predictions.")

    print(f"\nVerified rows: {len(predictions):,}")
    print("Prediction-to-test row alignment: PASSED")

    # Divide the test period into consecutive 50-step intervals.
    first_step = int(predictions["step"].min())
    predictions["period_start"] = (
        first_step
        + ((predictions["step"] - first_step) // 50) * 50
    )

    results = (
        predictions.groupby("period_start", sort=True)
        .apply(calculate_metrics, include_groups=False)
        .reset_index()
    )

    print("\nTEMPORAL PERFORMANCE")
    print("-" * 100)
    print(results.to_string(index=False, float_format=lambda x: f"{x:.6f}"))

    output_path = RESULTS_DIR / "xgboost_temporal_test_analysis.csv"
    results.to_csv(output_path, index=False)

    # Examine the most confident missed frauds.
    missed = predictions[
        (predictions["actual"] == 1)
        & (predictions["predicted_fraud"] == 0)
    ].sort_values("fraud_probability")

    print("\nLOWEST-SCORING MISSED FRAUDS")
    print("-" * 75)
    print(missed.head(10).to_string(index=False))

    print(f"\nTemporal analysis saved to: {output_path}")
    print("\nAnalysis completed.")


if __name__ == "__main__":
    main()
