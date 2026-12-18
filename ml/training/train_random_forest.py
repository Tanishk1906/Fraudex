
from pathlib import Path
import sys
import time

import joblib
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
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

FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def load_training_sample():

    print("\n1. Loading a controlled training sample...")
    
    chunks = []
    total_rows = 0
    total_frauds = 0

    for chunk_number, chunk in enumerate(
        pd.read_csv(
            DATA_DIR / "train.csv.gz",
            chunksize=250_000,
        )
    ):

        total_rows += len(chunk)

        frauds = chunk[chunk[TARGET_COLUMN] == 1]

        legitimate = chunk[chunk[TARGET_COLUMN] == 0].sample(
            frac=0.20,
            random_state=42 + chunk_number,
        )

        sampled_chunk = pd.concat(
            [frauds, legitimate],
            ignore_index=True,
        )

        chunks.append(sampled_chunk)
        total_frauds += len(frauds)

    sampled_df = pd.concat(
        chunks,
        ignore_index=True,
    )

    sampled_df = sampled_df.sample(
        frac=1,
        random_state=42,
    ).reset_index(drop=True)

    print("Original training rows:", f"{total_rows:,}")
    print("Sampled training rows:", f"{len(sampled_df):,}")
    print("Frauds retained:", f"{total_frauds:,}")
    print(
        "Legitimate transactions sampled:",
        f"{len(sampled_df) - total_frauds:,}",
    )

    return sampled_df


def main():

    start_time = time.time()

    print("=" * 75)
    print("FRAUDEX - RANDOM FOREST TRAINING")
    print("=" * 75)

    # Load sampled training data.
    train_df = load_training_sample()

    X_train = train_df[FEATURE_COLUMNS]
    y_train = train_df[TARGET_COLUMN]

    del train_df

    # Load the complete validation dataset.
    print("\n2. Loading complete validation data...")

    validation_df = pd.read_csv(
        DATA_DIR / "validation.csv.gz"
    )

    X_validation = validation_df[FEATURE_COLUMNS]
    y_validation = validation_df[TARGET_COLUMN]

    print("Validation rows:", f"{len(validation_df):,}")
    print("Validation frauds:", f"{int(y_validation.sum()):,}")

    # Fit preprocessing only on the training sample.
    print("\n3. Preprocessing...")

    preprocessor = build_preprocessor(
        scale_numeric=False
    )

    X_train_processed = preprocessor.fit_transform(X_train)

    del X_train

    X_validation_processed = preprocessor.transform(
        X_validation
    )

    print("Training matrix:", X_train_processed.shape)
    print("Validation matrix:", X_validation_processed.shape)

    # Train Random Forest.
    print("\n4. Training Random Forest...")

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=12,
        min_samples_leaf=5,
        class_weight="balanced_subsample",
        n_jobs=-1,
        random_state=42,
    )

    model.fit(
        X_train_processed,
        y_train,
    )

    print("Training completed.")

    # Evaluate on complete validation data.
    print("\n5. Evaluating on validation data...")
    print("-" * 75)

    probabilities = model.predict_proba(
        X_validation_processed
    )[:, 1]

    predictions = (probabilities >= 0.5).astype("int8")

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

    average_precision = average_precision_score(
        y_validation,
        probabilities,
    )

    tn, fp, fn, tp = confusion_matrix(
        y_validation,
        predictions,
        labels=[0, 1],
    ).ravel()

    print(f"Precision: {precision:.6f}")
    print(f"Recall: {recall:.6f}")
    print(f"F1-score: {f1:.6f}")
    print(f"Average Precision (AP): {average_precision:.6f}")

    print("\nConfusion Matrix:")
    print(f"True Negatives:  {tn:,}")
    print(f"False Positives: {fp:,}")
    print(f"False Negatives: {fn:,}")
    print(f"True Positives:  {tp:,}")

    # Save model and fitted preprocessor.
    print("\n6. Saving artifacts...")

    ARTIFACT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    joblib.dump(
        model,
        ARTIFACT_DIR / "random_forest.joblib",
    )

    joblib.dump(
        preprocessor,
        ARTIFACT_DIR / "random_forest_preprocessor.joblib",
    )

    elapsed = time.time() - start_time

    print("\nModel saved successfully.")
    print("Total execution time:", f"{elapsed:.2f} seconds")
    print("\nRandom Forest training completed!")


if __name__ == "__main__":
    main()
