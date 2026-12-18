
from pathlib import Path
import sys
import time

import joblib
import pandas as pd

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from ml.features.preprocessing import (
    build_preprocessor,
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
    TARGET_COLUMN,
)


DATA_DIR = PROJECT_ROOT / "data" / "processed"
ARTIFACT_DIR = PROJECT_ROOT / "ml" / "training" / "artifacts"

FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def main():

    print("=" * 75)
    print("FRAUDEX - LOGISTIC REGRESSION BASELINE")
    print("=" * 75)

    start_time = time.time()

    # 1. Load complete training and validation datasets.
    print("\n1. Loading datasets...")

    train_df = pd.read_csv(DATA_DIR / "train.csv.gz")
    validation_df = pd.read_csv(DATA_DIR / "validation.csv.gz")

    X_train = train_df[FEATURE_COLUMNS]
    y_train = train_df[TARGET_COLUMN]

    X_validation = validation_df[FEATURE_COLUMNS]
    y_validation = validation_df[TARGET_COLUMN]

    print(f"Training transactions: {len(X_train):,}")
    print(f"Training frauds: {y_train.sum():,}")

    print(f"Validation transactions: {len(X_validation):,}")
    print(f"Validation frauds: {y_validation.sum():,}")

    # 2. Fit preprocessing ONLY on training data.
    print("\n2. Fitting preprocessing...")

    preprocessor = build_preprocessor(scale_numeric=True)

    X_train_processed = preprocessor.fit_transform(X_train)

    X_validation_processed = preprocessor.transform(
        X_validation
    )

    print("Training matrix:", X_train_processed.shape)
    print("Validation matrix:", X_validation_processed.shape)

    # 3. Train Logistic Regression.
    print("\n3. Training Logistic Regression...")

    model = LogisticRegression(
        class_weight="balanced",
        solver="lbfgs",
        max_iter=200,
        random_state=42,
    )

    model.fit(X_train_processed, y_train)

    print("Model training completed.")

    # 4. Generate validation probabilities.
    print("\n4. Evaluating on validation data...")

    probabilities = model.predict_proba(
        X_validation_processed
    )[:, 1]

    # Initial evaluation threshold.
    threshold = 0.5

    predictions = (
        probabilities >= threshold
    ).astype("int8")

    precision = precision_score(
        y_validation,
        predictions,
        zero_division=0,
    )

    recall = recall_score(
        y_validation,
        predictions,
        zero_division=0,
    )

    f1 = f1_score(
        y_validation,
        predictions,
        zero_division=0,
    )

    pr_auc = average_precision_score(
        y_validation,
        probabilities,
    )

    tn, fp, fn, tp = confusion_matrix(
        y_validation,
        predictions,
        labels=[0, 1],
    ).ravel()

    # 5. Print evaluation report.
    print("\n" + "=" * 75)
    print("VALIDATION RESULTS")
    print("=" * 75)

    print(f"Probability threshold: {threshold}")
    print(f"Precision: {precision:.6f}")
    print(f"Recall:    {recall:.6f}")
    print(f"F1-score:  {f1:.6f}")
    print(f"PR-AUC:    {pr_auc:.6f}")

    print("\nConfusion Matrix")
    print("-" * 50)
    print("                  Predicted Legitimate  Predicted Fraud")
    print(f"Actual Legitimate       {tn:>10,}          {fp:>10,}")
    print(f"Actual Fraud            {fn:>10,}          {tp:>10,}")

    # 6. Save model and fitted preprocessing.
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    joblib.dump(
        model,
        ARTIFACT_DIR / "logistic_regression.joblib",
    )

    joblib.dump(
        preprocessor,
        ARTIFACT_DIR / "logistic_preprocessor.joblib",
    )

    elapsed = time.time() - start_time

    print("\nSaved artifacts:")
    print(ARTIFACT_DIR / "logistic_regression.joblib")
    print(ARTIFACT_DIR / "logistic_preprocessor.joblib")

    print(f"\nTotal execution time: {elapsed:.2f} seconds")

    print("\nLogistic Regression baseline completed!")


if __name__ == "__main__":
    main()
