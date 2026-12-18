
from pathlib import Path
import joblib
import pandas as pd
import numpy as np

from sklearn.metrics import (
    average_precision_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
)

ROOT = Path(__file__).resolve().parents[2]

TEST_PATH = ROOT / "data" / "processed" / "test.csv.gz"

MODEL_PATH = (
    ROOT / "ml" / "training" / "artifacts"
    / "xgboost_no_engineered.joblib"
)

PREPROCESSOR_PATH = (
    ROOT / "ml" / "training" / "artifacts"
    / "xgboost_no_engineered_preprocessor.joblib"
)

RESULTS_DIR = ROOT / "ml" / "evaluation" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# Frozen using validation data only.
FROZEN_THRESHOLD = 0.933448

FEATURES = [
    "step",
    "amount",
    "log_amount",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
    "type",
]

TARGET = "isFraud"


def main():
    print("=" * 75)
    print("FRAUDEX - FINAL CHRONOLOGICAL TEST EVALUATION")
    print("=" * 75)

    print("\nLoading test dataset...")
    test_df = pd.read_csv(TEST_PATH)

    X_test = test_df[FEATURES]
    y_test = test_df[TARGET].astype(int)

    print(f"Test transactions: {len(test_df):,}")
    print(f"Fraud transactions: {y_test.sum():,}")
    print(f"Fraud prevalence: {y_test.mean():.6%}")

    print("\nLoading frozen XGBoost model...")
    model = joblib.load(MODEL_PATH)
    preprocessor = joblib.load(PREPROCESSOR_PATH)

    print("\nTransforming test features...")
    X_test_processed = preprocessor.transform(X_test)

    print(f"Processed test shape: {X_test_processed.shape}")

    print("\nGenerating fraud probabilities...")
    probabilities = model.predict_proba(X_test_processed)[:, 1]

    predictions = (
        probabilities >= FROZEN_THRESHOLD
    ).astype(int)

    ap = average_precision_score(y_test, probabilities)
    precision = precision_score(
        y_test, predictions, zero_division=0
    )
    recall = recall_score(
        y_test, predictions, zero_division=0
    )
    f1 = f1_score(
        y_test, predictions, zero_division=0
    )

    tn, fp, fn, tp = confusion_matrix(
        y_test, predictions, labels=[0, 1]
    ).ravel()

    print("\n" + "=" * 75)
    print("FINAL TEST RESULTS")
    print("=" * 75)

    print(f"Frozen threshold: {FROZEN_THRESHOLD}")
    print(f"Average Precision: {ap:.6f}")
    print(f"Precision:         {precision:.6f}")
    print(f"Recall:            {recall:.6f}")
    print(f"F1 Score:          {f1:.6f}")

    print("\nConfusion Matrix:")
    print(f"True Negatives:  {tn:,}")
    print(f"False Positives: {fp:,}")
    print(f"False Negatives: {fn:,}")
    print(f"True Positives:  {tp:,}")

    print(f"\nTotal alerts: {tp + fp:,}")

    print("\nClassification Report:")
    print(
        classification_report(
            y_test,
            predictions,
            target_names=["Legitimate", "Fraud"],
            zero_division=0,
        )
    )

    # Save test predictions for later analysis.
    output = pd.DataFrame({
        "actual": y_test.to_numpy(),
        "fraud_probability": probabilities,
        "predicted_fraud": predictions,
        "step": test_df["step"].to_numpy(),
    })

    output_path = RESULTS_DIR / "xgboost_final_test_predictions.csv"
    output.to_csv(output_path, index=False)

    print(f"\nTest predictions saved to: {output_path}")

    print("\nEvaluation completed.")


if __name__ == "__main__":
    main()
