
from pathlib import Path
import sys
import gc

import joblib
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score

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

    return sampled_df.sample(
        frac=1,
        random_state=42,
    ).reset_index(drop=True)


def main():

    print("=" * 75)
    print("FRAUDEX - RANDOM FOREST WITHOUT ENGINEERED BALANCE FEATURES")
    print("=" * 75)

    print("\n1. Loading training sample...")

    train_df = load_training_sample()

    numeric_features = [
        f for f in NUMERIC_FEATURES
        if f not in REMOVED_FEATURES
    ]

    feature_columns = (
        numeric_features + CATEGORICAL_FEATURES
    )

    X_train = train_df[feature_columns]
    y_train = train_df[TARGET_COLUMN]

    print("Training rows:", f"{len(train_df):,}")
    print("Training frauds:", f"{int(y_train.sum()):,}")
    print("Features:", len(feature_columns))

    print("\n2. Loading validation data...")

    validation_df = pd.read_csv(
        DATA_DIR / "validation.csv.gz"
    )

    X_validation = validation_df[feature_columns]
    y_validation = validation_df[TARGET_COLUMN]

    print("Validation rows:", f"{len(validation_df):,}")
    print("Validation frauds:", f"{int(y_validation.sum()):,}")

    print("\n3. Preprocessing...")

    preprocessor = build_preprocessor(
        scale_numeric=False,
        numeric_features=numeric_features,
        categorical_features=CATEGORICAL_FEATURES,
    )

    X_train_processed = preprocessor.fit_transform(X_train)
    del X_train

    X_validation_processed = preprocessor.transform(X_validation)

    print("\n4. Training model...")

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=12,
        min_samples_leaf=5,
        class_weight="balanced_subsample",
        n_jobs=-1,
        random_state=42,
    )

    model.fit(X_train_processed, y_train)

    print("\n5. Generating validation scores...")

    probabilities = model.predict_proba(
        X_validation_processed
    )[:, 1]

    ap = average_precision_score(
        y_validation,
        probabilities,
    )

    print(f"Validation Average Precision: {ap:.6f}")

    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    predictions_df = pd.DataFrame({
        "isFraud": y_validation.to_numpy(),
        "fraud_probability": probabilities,
    })

    predictions_path = (
        RESULT_DIR / "rf_no_engineered_validation_scores.csv"
    )

    predictions_df.to_csv(
        predictions_path,
        index=False,
    )

    joblib.dump(
        model,
        ARTIFACT_DIR / "rf_no_engineered.joblib",
    )

    joblib.dump(
        preprocessor,
        ARTIFACT_DIR / "rf_no_engineered_preprocessor.joblib",
    )

    print("\nSaved validation scores:", predictions_path)
    print("Saved model and preprocessor.")
    print("\nExperiment completed!")

    del X_validation_processed
    gc.collect()


if __name__ == "__main__":
    main()
