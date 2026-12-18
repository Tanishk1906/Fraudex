
from pathlib import Path
import sys
import time
import gc

import pandas as pd

from sklearn.ensemble import RandomForestClassifier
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
RESULT_DIR = PROJECT_ROOT / "ml" / "evaluation" / "results"

ENGINEERED_BALANCE = [
    "origin_balance_residual",
    "origin_balance_consistent",
    "destination_balance_change",
    "destination_balance_unchanged",
]

RAW_BALANCE = [
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
]

EXPERIMENTS = {
    "Full features": [],
    "Without engineered balance features": ENGINEERED_BALANCE,
    "Without all balance features": ENGINEERED_BALANCE + RAW_BALANCE,
}


def load_training_sample():

    print("\nLoading controlled training sample...")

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


def evaluate_experiment(
    experiment_name,
    removed_features,
    train_df,
    validation_df,
):

    print("\n" + "=" * 75)
    print("EXPERIMENT:", experiment_name)
    print("=" * 75)

    numeric_features = [
        feature
        for feature in NUMERIC_FEATURES
        if feature not in removed_features
    ]

    categorical_features = CATEGORICAL_FEATURES.copy()

    feature_columns = (
        numeric_features + categorical_features
    )

    X_train = train_df[feature_columns]
    y_train = train_df[TARGET_COLUMN]

    X_validation = validation_df[feature_columns]
    y_validation = validation_df[TARGET_COLUMN]

    print("Features used:", len(feature_columns))

    # Build preprocessing using only the selected features.
    preprocessor = build_preprocessor(
        scale_numeric=False,
        numeric_features=numeric_features,
        categorical_features=categorical_features,
    )

    X_train_processed = preprocessor.fit_transform(X_train)
    X_validation_processed = preprocessor.transform(X_validation)

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=12,
        min_samples_leaf=5,
        class_weight="balanced_subsample",
        n_jobs=-1,
        random_state=42,
    )

    start = time.time()

    model.fit(
        X_train_processed,
        y_train,
    )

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

    elapsed = time.time() - start

    print("\nValidation results")
    print("-" * 50)
    print(f"Precision:       {precision:.6f}")
    print(f"Recall:          {recall:.6f}")
    print(f"F1-score:        {f1:.6f}")
    print(f"Average Precision: {ap:.6f}")

    print("\nConfusion Matrix")
    print("TN:", f"{tn:,}")
    print("FP:", f"{fp:,}")
    print("FN:", f"{fn:,}")
    print("TP:", f"{tp:,}")

    print("Training + evaluation time:", f"{elapsed:.2f} seconds")

    result = {
        "experiment": experiment_name,
        "features_used": len(feature_columns),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "average_precision": ap,
        "true_negatives": tn,
        "false_positives": fp,
        "false_negatives": fn,
        "true_positives": tp,
        "elapsed_seconds": elapsed,
    }

    del X_train_processed
    del X_validation_processed
    del model
    del preprocessor
    gc.collect()

    return result


def main():

    print("=" * 75)
    print("FRAUDEX - RANDOM FOREST FEATURE ABLATION")
    print("=" * 75)

    RESULT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    train_df = load_training_sample()

    print("\nLoading complete validation data...")

    validation_df = pd.read_csv(
        DATA_DIR / "validation.csv.gz"
    )

    print("Validation rows:", f"{len(validation_df):,}")
    print(
        "Validation frauds:",
        f"{int(validation_df[TARGET_COLUMN].sum()):,}",
    )

    results = []

    for experiment_name, removed_features in EXPERIMENTS.items():

        result = evaluate_experiment(
            experiment_name,
            removed_features,
            train_df,
            validation_df,
        )

        results.append(result)

    results_df = pd.DataFrame(results)

    output_path = RESULT_DIR / "random_forest_ablation.csv"

    results_df.to_csv(
        output_path,
        index=False,
    )

    print("\n" + "=" * 75)
    print("FINAL ABLATION COMPARISON")
    print("=" * 75)

    print(
        results_df[
            [
                "experiment",
                "features_used",
                "precision",
                "recall",
                "f1",
                "average_precision",
                "false_positives",
                "false_negatives",
            ]
        ].to_string(
            index=False,
            formatters={
                "precision": lambda x: f"{x:.6f}",
                "recall": lambda x: f"{x:.6f}",
                "f1": lambda x: f"{x:.6f}",
                "average_precision": lambda x: f"{x:.6f}",
            },
        )
    )

    print("\nResults saved to:")
    print(output_path)

    print("\nFeature ablation completed!")


if __name__ == "__main__":
    main()
