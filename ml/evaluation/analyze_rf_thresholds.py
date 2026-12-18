
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.metrics import (
    precision_recall_curve,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = (
    PROJECT_ROOT
    / "ml"
    / "evaluation"
    / "results"
    / "rf_no_engineered_validation_scores.csv"
)

OUTPUT_PATH = (
    PROJECT_ROOT
    / "ml"
    / "evaluation"
    / "results"
    / "rf_threshold_analysis.csv"
)


def evaluate_threshold(y_true, probabilities, threshold):

    predictions = (
        probabilities >= threshold
    ).astype("int8")

    precision = precision_score(
        y_true,
        predictions,
        zero_division=0,
    )

    recall = recall_score(
        y_true,
        predictions,
        zero_division=0,
    )

    f1 = f1_score(
        y_true,
        predictions,
        zero_division=0,
    )

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        predictions,
        labels=[0, 1],
    ).ravel()

    return {
        "threshold": threshold,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "true_positives": tp,
        "false_positives": fp,
        "true_negatives": tn,
        "false_negatives": fn,
        "total_alerts": tp + fp,
    }


def main():

    print("=" * 75)
    print("FRAUDEX - RANDOM FOREST THRESHOLD ANALYSIS")
    print("=" * 75)

    print("\n1. Loading saved validation scores...")

    df = pd.read_csv(INPUT_PATH)

    y_true = df["isFraud"].to_numpy()
    probabilities = df["fraud_probability"].to_numpy()

    print("Validation transactions:", f"{len(df):,}")
    print("Actual frauds:", f"{int(y_true.sum()):,}")
    print(
        "Fraud prevalence:",
        f"{y_true.mean() * 100:.6f}%",
    )

    print("\n2. Calculating precision-recall curve...")

    precision_values, recall_values, thresholds = (
        precision_recall_curve(
            y_true,
            probabilities,
        )
    )

    print("Average Precision:", end=" ")

    from sklearn.metrics import average_precision_score

    print(
        f"{average_precision_score(y_true, probabilities):.6f}"
    )

    results = []

    # Evaluate the existing 0.5 threshold.
    results.append(
        evaluate_threshold(
            y_true,
            probabilities,
            0.5,
        )
    )

    # Find the best precision while meeting each recall target.
    recall_targets = [0.90, 0.95, 0.99, 1.00]

    print("\n3. Finding operating thresholds...")

    for target in recall_targets:

        valid_indices = np.where(
            recall_values[:-1] >= target
        )[0]

        if len(valid_indices) == 0:
            print(
                f"No threshold achieves recall {target:.0%}"
            )
            continue

        best_index = valid_indices[
            np.argmax(precision_values[valid_indices])
        ]

        best_threshold = thresholds[best_index]

        result = evaluate_threshold(
            y_true,
            probabilities,
            best_threshold,
        )

        result["recall_target"] = target

        results.append(result)

    results_df = pd.DataFrame(results)

    # Remove duplicate thresholds from the report.
    results_df = results_df.drop_duplicates(
        subset=["threshold"]
    )

    print("\n4. Threshold comparison")
    print("-" * 75)

    display_columns = [
        "threshold",
        "precision",
        "recall",
        "f1",
        "true_positives",
        "false_positives",
        "false_negatives",
        "total_alerts",
    ]

    print(
        results_df[display_columns].to_string(
            index=False,
            formatters={
                "threshold": lambda x: f"{x:.6f}",
                "precision": lambda x: f"{x:.6f}",
                "recall": lambda x: f"{x:.6f}",
                "f1": lambda x: f"{x:.6f}",
            },
        )
    )

    print("\n5. Saving results...")

    results_df.to_csv(
        OUTPUT_PATH,
        index=False,
    )

    print("Saved:", OUTPUT_PATH)
    print("\nThreshold analysis completed!")


if __name__ == "__main__":
    main()
