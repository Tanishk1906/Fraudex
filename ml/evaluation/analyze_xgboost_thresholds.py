
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.metrics import (
    average_precision_score,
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
    / "xgboost_validation_scores.csv"
)

OUTPUT_PATH = (
    PROJECT_ROOT
    / "ml"
    / "evaluation"
    / "results"
    / "xgboost_threshold_analysis.csv"
)


def evaluate_threshold(y_true, probabilities, threshold):

    predictions = (probabilities >= threshold).astype("int8")

    precision = precision_score(
        y_true, predictions, zero_division=0
    )
    recall = recall_score(
        y_true, predictions, zero_division=0
    )
    f1 = f1_score(
        y_true, predictions, zero_division=0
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
        "false_negatives": fn,
        "total_alerts": tp + fp,
    }


def main():

    print("=" * 75)
    print("FRAUDEX - XGBOOST THRESHOLD ANALYSIS")
    print("=" * 75)

    print("\n1. Loading validation scores...")

    df = pd.read_csv(INPUT_PATH)

    y_true = df["isFraud"].to_numpy()
    probabilities = df["fraud_probability"].to_numpy()

    print("Transactions:", f"{len(df):,}")
    print("Frauds:", f"{int(y_true.sum()):,}")

    ap = average_precision_score(
        y_true,
        probabilities,
    )

    print(f"Average Precision: {ap:.6f}")

    print("\n2. Calculating precision-recall curve...")

    precisions, recalls, thresholds = precision_recall_curve(
        y_true,
        probabilities,
    )

    results = []

    # Existing threshold.
    results.append(
        evaluate_threshold(
            y_true,
            probabilities,
            0.5,
        )
    )

    print("\n3. Finding operating thresholds...")

    for target_recall in [0.90, 0.95, 0.99, 1.00]:

        eligible = np.where(
            recalls[:-1] >= target_recall
        )[0]

        if len(eligible) == 0:
            print(
                f"No threshold achieves {target_recall:.0%} recall."
            )
            continue

        best_index = eligible[
            np.argmax(precisions[eligible])
        ]

        threshold = thresholds[best_index]

        result = evaluate_threshold(
            y_true,
            probabilities,
            threshold,
        )

        result["recall_target"] = target_recall
        results.append(result)

    results_df = pd.DataFrame(results)

    results_df = results_df.drop_duplicates(
        subset=["threshold"]
    )

    print("\n4. Threshold comparison")
    print("-" * 75)

    columns = [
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
        results_df[columns].to_string(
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

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    results_df.to_csv(
        OUTPUT_PATH,
        index=False,
    )

    print("Saved:", OUTPUT_PATH)
    print("\nXGBoost threshold analysis completed!")


if __name__ == "__main__":
    main()
