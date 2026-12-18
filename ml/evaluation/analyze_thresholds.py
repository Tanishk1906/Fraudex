
from pathlib import Path
import sys

import joblib
import pandas as pd

from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    precision_recall_curve,
    precision_score,
    recall_score,
    f1_score,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

DATA_DIR = PROJECT_ROOT / "data" / "processed"
ARTIFACT_DIR = PROJECT_ROOT / "ml" / "training" / "artifacts"

from ml.features.preprocessing import (
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
    TARGET_COLUMN,
)

FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def main():

    print("=" * 75)
    print("FRAUDEX - CLASSIFICATION THRESHOLD ANALYSIS")
    print("=" * 75)

    # Load validation data and saved model artifacts.
    print("\n1. Loading validation data and model...")

    validation_df = pd.read_csv(
        DATA_DIR / "validation.csv.gz"
    )

    X_validation = validation_df[FEATURE_COLUMNS]
    y_validation = validation_df[TARGET_COLUMN]

    model = joblib.load(
        ARTIFACT_DIR / "logistic_regression.joblib"
    )

    preprocessor = joblib.load(
        ARTIFACT_DIR / "logistic_preprocessor.joblib"
    )

    # Transform validation data using the already fitted preprocessor.
    X_validation_processed = preprocessor.transform(
        X_validation
    )

    # Generate fraud probabilities.
    probabilities = model.predict_proba(
        X_validation_processed
    )[:, 1]

    print("Validation transactions:", len(y_validation))
    print("Validation frauds:", int(y_validation.sum()))

    print("\n2. Ranking performance")
    print("-" * 75)

    pr_auc = average_precision_score(
        y_validation,
        probabilities,
    )

    print(f"PR-AUC: {pr_auc:.6f}")

    # Generate precision-recall values for all thresholds.
    precisions, recalls, thresholds = precision_recall_curve(
        y_validation,
        probabilities,
    )

    # Report the best precision possible while maintaining
    # each required minimum recall.
    print("\n3. Thresholds for different recall requirements")
    print("-" * 75)

    print(
        f"{'Recall target':<16}"
        f"{'Threshold':<16}"
        f"{'Precision':<16}"
        f"{'Actual recall':<16}"
        f"{'F1-score':<12}"
    )

    for target_recall in [0.90, 0.95, 0.99, 1.00]:

        eligible = recalls[:-1] >= target_recall

        if not eligible.any():
            print(f"{target_recall:<16.0%}No suitable threshold")
            continue

        eligible_indices = [
            i for i, valid in enumerate(eligible) if valid
        ]

        best_index = max(
            eligible_indices,
            key=lambda i: precisions[i],
        )

        threshold = thresholds[best_index]
        precision = precisions[best_index]
        recall = recalls[best_index]

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall > 0
            else 0
        )

        print(
            f"{target_recall:<16.0%}"
            f"{threshold:<16.6f}"
            f"{precision:<16.6f}"
            f"{recall:<16.6f}"
            f"{f1:<12.6f}"
        )

    # Explicitly compare against the original threshold.
    print("\n4. Original threshold comparison")
    print("-" * 75)

    predictions = (probabilities >= 0.5).astype("int8")

    tn, fp, fn, tp = confusion_matrix(
        y_validation,
        predictions,
        labels=[0, 1],
    ).ravel()

    print("Threshold: 0.5")
    print(f"Precision: {precision_score(y_validation, predictions, zero_division=0):.6f}")
    print(f"Recall: {recall_score(y_validation, predictions, zero_division=0):.6f}")
    print(f"F1-score: {f1_score(y_validation, predictions, zero_division=0):.6f}")
    print(f"True positives: {tp:,}")
    print(f"False positives: {fp:,}")
    print(f"False negatives: {fn:,}")
    print(f"True negatives: {tn:,}")

    print("\nThreshold analysis completed!")


if __name__ == "__main__":
    main()
