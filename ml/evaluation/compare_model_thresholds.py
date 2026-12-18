
from pathlib import Path

import pandas as pd
from sklearn.metrics import (
    precision_recall_curve,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RESULT_DIR = (
    PROJECT_ROOT / "ml" / "evaluation" / "results"
)

MODEL_FILES = {
    "Logistic Regression": (
        "logistic_no_engineered_validation_scores.csv"
    ),
    "Random Forest": (
        "rf_no_engineered_validation_scores.csv"
    ),
    "XGBoost": (
        "xgboost_validation_scores.csv"
    ),
}

RECALL_TARGETS = [0.90, 0.95, 0.99, 1.00]


def evaluate(y_true, probabilities, threshold):

    predictions = (
        probabilities >= threshold
    ).astype("int8")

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
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "TN": tn,
        "total_alerts": tp + fp,
    }


def main():

    print("=" * 85)
    print("FRAUDEX - THREE-MODEL OPERATING POINT COMPARISON")
    print("=" * 85)

    all_results = []

    for model_name, filename in MODEL_FILES.items():

        print(f"\nLoading {model_name} scores...")

        df = pd.read_csv(RESULT_DIR / filename)

        y_true = df["isFraud"].to_numpy()
        probabilities = df["fraud_probability"].to_numpy()

        if not df["isFraud"].equals(
            pd.read_csv(
                RESULT_DIR / MODEL_FILES["Logistic Regression"]
            )["isFraud"]
        ):
            raise ValueError(
                f"Validation labels differ for {model_name}"
            )

        precision_values, recall_values, thresholds = (
            precision_recall_curve(
                y_true,
                probabilities,
            )
        )

        # Default threshold.
        result = evaluate(
            y_true,
            probabilities,
            0.5,
        )

        result["model"] = model_name
        result["recall_target"] = "Default 0.5"
        all_results.append(result)

        # Select the highest precision among thresholds
        # that satisfy each requested recall target.
        for target in RECALL_TARGETS:

            valid_indices = [
                i for i, recall in enumerate(recall_values[:-1])
                if recall >= target
            ]

            if not valid_indices:
                continue

            best_index = max(
                valid_indices,
                key=lambda i: precision_values[i],
            )

            threshold = thresholds[best_index]

            result = evaluate(
                y_true,
                probabilities,
                threshold,
            )

            result["model"] = model_name
            result["recall_target"] = f"{target:.0%}"

            all_results.append(result)

    results_df = pd.DataFrame(all_results)

    output_path = (
        RESULT_DIR / "three_model_threshold_comparison.csv"
    )

    results_df.to_csv(
        output_path,
        index=False,
    )

    print("\n" + "=" * 85)
    print("FINAL COMPARISON")
    print("=" * 85)

    columns = [
        "model",
        "recall_target",
        "threshold",
        "precision",
        "recall",
        "f1",
        "TP",
        "FP",
        "FN",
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

    print("\nSaved comparison:", output_path)


if __name__ == "__main__":
    main()
