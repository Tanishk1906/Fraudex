
from pathlib import Path
import sys
import time
import gc

import joblib
import pandas as pd
import xgboost as xgb

from sklearn.metrics import (
    average_precision_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from ml.features.preprocessing import (
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
    TARGET_COLUMN,
    build_preprocessor,
)

DATA_DIR = PROJECT_ROOT / "data" / "processed"
ARTIFACT_DIR = PROJECT_ROOT / "ml" / "training" / "artifacts"
RESULT_DIR = PROJECT_ROOT / "ml" / "evaluation" / "results"

REMOVED_FEATURES = [
    "origin_balance_residual",
    "origin_balance_consistent",
    "destination_balance_change",
    "destination_balance_unchanged",
]


def load_training_sample():

    print("\n1. Loading controlled training sample...")

    chunks = []

    for chunk_number, chunk in enumerate(
        pd.read_csv(
            DATA_DIR / "train.csv.gz",
            chunksize=250_000,
        )
    ):

        frauds = chunk[chunk[TARGET_COLUMN] == 1]

        legitimate = chunk[
            chunk[TARGET_COLUMN] == 0
        ].sample(
            frac=0.20,
            random_state=42 + chunk_number,
        )

        chunks.append(
            pd.concat(
                [frauds, legitimate],
                ignore_index=True,
            )
        )

    sampled_df = pd.concat(
        chunks,
        ignore_index=True,
    )

    sampled_df = sampled_df.sample(
        frac=1,
        random_state=42,
    ).reset_index(drop=True)

    print("Sampled training rows:", f"{len(sampled_df):,}")
    print(
        "Training frauds:",
        f"{int(sampled_df[TARGET_COLUMN].sum()):,}",
    )

    return sampled_df


def main():

    start_time = time.time()

    print("=" * 75)
    print("FRAUDEX - XGBOOST TRAINING")
    print("=" * 75)

    train_df = load_training_sample()

    numeric_features = [
        feature
        for feature in NUMERIC_FEATURES
        if feature not in REMOVED_FEATURES
    ]

    feature_columns = (
        numeric_features + CATEGORICAL_FEATURES
    )

    X_train = train_df[feature_columns]
    y_train = train_df[TARGET_COLUMN]

    print("\n2. Training class distribution")

    positive_count = int(y_train.sum())
    negative_count = len(y_train) - positive_count

    scale_pos_weight = negative_count / positive_count

    print("Frauds:", f"{positive_count:,}")
    print("Legitimate:", f"{negative_count:,}")
    print("scale_pos_weight:", f"{scale_pos_weight:.4f}")

    del train_df

    print("\n3. Loading validation data...")

    validation_df = pd.read_csv(
        DATA_DIR / "validation.csv.gz"
    )

    X_validation = validation_df[feature_columns]
    y_validation = validation_df[TARGET_COLUMN]

    print("Validation rows:", f"{len(validation_df):,}")
    print("Validation frauds:", f"{int(y_validation.sum()):,}")

    print("\n4. Preprocessing...")

    preprocessor = build_preprocessor(
        scale_numeric=False,
        numeric_features=numeric_features,
        categorical_features=CATEGORICAL_FEATURES,
    )

    X_train_processed = preprocessor.fit_transform(X_train)

    del X_train

    X_validation_processed = preprocessor.transform(
        X_validation
    )

    print("Training matrix:", X_train_processed.shape)
    print("Validation matrix:", X_validation_processed.shape)

    print("\n5. Training XGBoost...")

    model = xgb.XGBClassifier(
        n_estimators=400,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_weight=5,
        reg_lambda=1.0,
        objective="binary:logistic",
        eval_metric="aucpr",
        scale_pos_weight=scale_pos_weight,
        tree_method="hist",
        n_jobs=-1,
        random_state=42,
    )

    model.fit(
        X_train_processed,
        y_train,
        verbose=False,
    )

    print("Training completed.")

    print("\n6. Evaluating on validation data...")

    probabilities = model.predict_proba(
        X_validation_processed
    )[:, 1]

    predictions = (
        probabilities >= 0.5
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

    ap = average_precision_score(
        y_validation,
        probabilities,
    )

    tn, fp, fn, tp = confusion_matrix(
        y_validation,
        predictions,
        labels=[0, 1],
    ).ravel()

    print("\nValidation metrics")
    print("-" * 50)
    print(f"Precision: {precision:.6f}")
    print(f"Recall: {recall:.6f}")
    print(f"F1-score: {f1:.6f}")
    print(f"Average Precision: {ap:.6f}")

    print("\nConfusion Matrix")
    print("TN:", f"{tn:,}")
    print("FP:", f"{fp:,}")
    print("FN:", f"{fn:,}")
    print("TP:", f"{tp:,}")

    print("\n7. Saving artifacts...")

    ARTIFACT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    RESULT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    joblib.dump(
        model,
        ARTIFACT_DIR / "xgboost_no_engineered.joblib",
    )

    joblib.dump(
        preprocessor,
        ARTIFACT_DIR / "xgboost_no_engineered_preprocessor.joblib",
    )

    predictions_df = pd.DataFrame({
        "isFraud": y_validation.to_numpy(),
        "fraud_probability": probabilities,
    })

    predictions_path = (
        RESULT_DIR / "xgboost_validation_scores.csv"
    )

    predictions_df.to_csv(
        predictions_path,
        index=False,
    )

    elapsed = time.time() - start_time

    print("\nValidation scores saved:", predictions_path)
    print("Model and preprocessor saved.")
    print("Total execution time:", f"{elapsed:.2f} seconds")

    del X_train_processed
    del X_validation_processed
    gc.collect()

    print("\nXGBoost training completed!")


if __name__ == "__main__":
    main()
