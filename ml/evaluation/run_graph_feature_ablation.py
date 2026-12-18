
from pathlib import Path
import sys
import time
import gc

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb

from sklearn.metrics import (
    average_precision_score,
    precision_recall_curve,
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
GRAPH_DIR = DATA_DIR / "graph"

ARTIFACT_DIR = (
    PROJECT_ROOT
    / "ml"
    / "training"
    / "artifacts"
    / "graph_ablation"
)

RESULT_DIR = (
    PROJECT_ROOT
    / "ml"
    / "evaluation"
    / "results"
    / "graph_ablation"
)

CHUNK_SIZE = 250_000
TARGET_RECALL = 0.90

REMOVED_FEATURES = [
    "origin_balance_residual",
    "origin_balance_consistent",
    "destination_balance_change",
    "destination_balance_unchanged",
]

GRAPH_FEATURES = [
    "sender_previous_outgoing_count",
    "sender_previous_outgoing_amount",
    "sender_previous_unique_receivers",
    "sender_previous_incoming_count",
    "sender_previous_incoming_amount",
    "sender_previous_unique_senders",
    "receiver_previous_incoming_count",
    "receiver_previous_incoming_amount",
    "receiver_previous_unique_senders",
    "receiver_previous_outgoing_count",
    "receiver_previous_outgoing_amount",
    "receiver_previous_unique_receivers",
]

RECEIVER_FEATURES = [
    "receiver_previous_incoming_count",
    "receiver_previous_incoming_amount",
    "receiver_previous_unique_senders",
]

SELECTED_FIVE_FEATURES = [
    "receiver_previous_incoming_count",
    "receiver_previous_incoming_amount",
    "receiver_previous_unique_senders",
    "sender_previous_outgoing_count",
    "sender_previous_unique_receivers",
]

EXPERIMENTS = {
    "baseline": [],
    "all_12_graph": GRAPH_FEATURES,
    "receiver_history_3": RECEIVER_FEATURES,
    "selected_graph_5": SELECTED_FIVE_FEATURES,
}

KEY_COLUMNS = ["step", "type", "amount", "isFraud"]


def load_training_sample():

    print("\n1. Reproducing original controlled sample...")

    chunks = []
    offset = 0

    train_path = DATA_DIR / "train.csv.gz"

    for chunk_number, chunk in enumerate(
        pd.read_csv(
            train_path,
            chunksize=CHUNK_SIZE,
        )
    ):

        chunk["_row_id"] = np.arange(
            offset,
            offset + len(chunk),
        )

        offset += len(chunk)

        frauds = chunk[
            chunk[TARGET_COLUMN] == 1
        ]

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

    print("Sampled rows:", f"{len(sampled_df):,}")
    print(
        "Frauds:",
        f"{int(sampled_df[TARGET_COLUMN].sum()):,}",
    )

    return sampled_df


def attach_training_graph_features(train_df):

    print("\n2. Attaching sampled training graph features...")

    graph_path = (
        GRAPH_DIR
        / "historical_graph_features_steps_001_323.csv.gz"
    )

    selected_ids = train_df["_row_id"].to_numpy()
    selected_id_set = set(selected_ids.tolist())

    graph_chunks = []
    offset = 0

    for chunk in pd.read_csv(
        graph_path,
        usecols=GRAPH_FEATURES,
        chunksize=CHUNK_SIZE,
    ):

        row_ids = np.arange(
            offset,
            offset + len(chunk),
        )

        mask = np.isin(
            row_ids,
            selected_ids,
        )

        if mask.any():

            selected = chunk.loc[mask].copy()
            selected["_row_id"] = row_ids[mask]

            graph_chunks.append(selected)

        offset += len(chunk)

    if offset != 4_463_587:
        raise ValueError(
            f"Unexpected graph training rows: {offset}"
        )

    graph_df = pd.concat(
        graph_chunks,
        ignore_index=True,
    )

    if len(graph_df) != len(selected_id_set):
        raise ValueError(
            "Sampled graph rows do not match training sample."
        )

    graph_df = (
        graph_df
        .set_index("_row_id")
        .loc[selected_ids]
        .reset_index(drop=True)
    )

    for feature in GRAPH_FEATURES:
        train_df[feature] = graph_df[feature].to_numpy()

    del graph_chunks, graph_df
    gc.collect()

    print("Graph features attached successfully.")

    return train_df


def load_validation_data():

    print("\n3. Loading validation data...")

    validation_df = pd.read_csv(
        DATA_DIR / "validation.csv.gz"
    )

    graph_validation_path = (
        GRAPH_DIR
        / "historical_graph_features_steps_324_378.csv.gz"
    )

    graph_df = pd.read_csv(
        graph_validation_path,
        usecols=KEY_COLUMNS + GRAPH_FEATURES,
    )

    pd.testing.assert_frame_equal(
        validation_df[KEY_COLUMNS].reset_index(drop=True),
        graph_df[KEY_COLUMNS].reset_index(drop=True),
        check_dtype=False,
        check_exact=True,
    )

    for feature in GRAPH_FEATURES:
        validation_df[feature] = graph_df[feature].to_numpy()

    print("Validation rows:", f"{len(validation_df):,}")
    print("Validation frauds:", f"{int(validation_df[TARGET_COLUMN].sum()):,}")
    print("Validation graph alignment: PASSED")

    del graph_df
    gc.collect()

    return validation_df


def select_threshold(y_true, probabilities):

    precisions, recalls, thresholds = precision_recall_curve(
        y_true,
        probabilities,
    )

    eligible = np.where(
        recalls[:-1] >= TARGET_RECALL
    )[0]

    if len(eligible) == 0:
        raise ValueError(
            "No threshold achieves the target recall."
        )

    best_index = eligible[
        np.argmax(precisions[eligible])
    ]

    return float(thresholds[best_index])


def evaluate_model(y_true, probabilities, threshold):

    predictions = (
        probabilities >= threshold
    ).astype("int8")

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        predictions,
        labels=[0, 1],
    ).ravel()

    return {
        "threshold": threshold,
        "average_precision": average_precision_score(
            y_true,
            probabilities,
        ),
        "precision": precision_score(
            y_true,
            predictions,
            zero_division=0,
        ),
        "recall": recall_score(
            y_true,
            predictions,
            zero_division=0,
        ),
        "f1": f1_score(
            y_true,
            predictions,
            zero_division=0,
        ),
        "true_positives": int(tp),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "true_negatives": int(tn),
        "total_alerts": int(tp + fp),
    }


def run_experiment(
    experiment_name,
    graph_features,
    train_df,
    validation_df,
    base_numeric_features,
):

    print("\n" + "=" * 75)
    print("EXPERIMENT:", experiment_name)
    print("=" * 75)

    numeric_features = (
        base_numeric_features + graph_features
    )

    feature_columns = (
        numeric_features + CATEGORICAL_FEATURES
    )

    X_train = train_df[feature_columns]
    y_train = train_df[TARGET_COLUMN]

    X_validation = validation_df[feature_columns]
    y_validation = validation_df[TARGET_COLUMN]

    positive_count = int(y_train.sum())
    negative_count = len(y_train) - positive_count

    scale_pos_weight = (
        negative_count / positive_count
    )

    print("Training rows:", f"{len(X_train):,}")
    print("Training frauds:", f"{positive_count:,}")
    print("Graph features:", len(graph_features))
    print("scale_pos_weight:", f"{scale_pos_weight:.6f}")

    preprocessor = build_preprocessor(
        scale_numeric=False,
        numeric_features=numeric_features,
        categorical_features=CATEGORICAL_FEATURES,
    )

    X_train_processed = preprocessor.fit_transform(
        X_train
    )

    X_validation_processed = preprocessor.transform(
        X_validation
    )

    print("Training matrix:", X_train_processed.shape)
    print("Validation matrix:", X_validation_processed.shape)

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

    print("\nTraining XGBoost...")

    model.fit(
        X_train_processed,
        y_train,
        verbose=False,
    )

    print("Training completed.")

    probabilities = model.predict_proba(
        X_validation_processed
    )[:, 1]

    threshold = select_threshold(
        y_validation,
        probabilities,
    )

    metrics = evaluate_model(
        y_validation,
        probabilities,
        threshold,
    )

    metrics["experiment"] = experiment_name
    metrics["graph_feature_count"] = len(graph_features)
    metrics["training_rows"] = len(X_train)
    metrics["validation_rows"] = len(X_validation)

    print("\nValidation results at 90% target recall")
    print("-" * 55)

    for key, value in metrics.items():
        if isinstance(value, float):
            print(f"{key}: {value:.6f}")
        else:
            print(f"{key}: {value}")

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
        ARTIFACT_DIR / f"xgboost_{experiment_name}.joblib",
    )

    joblib.dump(
        preprocessor,
        ARTIFACT_DIR / f"preprocessor_{experiment_name}.joblib",
    )

    pd.DataFrame({
        "isFraud": y_validation.to_numpy(),
        "fraud_probability": probabilities,
    }).to_csv(
        RESULT_DIR / f"{experiment_name}_scores.csv",
        index=False,
    )

    del (
        X_train,
        X_validation,
        X_train_processed,
        X_validation_processed,
        probabilities,
        model,
        preprocessor,
    )

    gc.collect()

    return metrics


def main():

    start_time = time.time()

    print("=" * 75)
    print("FRAUDEX - CONTROLLED GRAPH FEATURE ABLATION")
    print("=" * 75)

    base_numeric_features = [
        feature
        for feature in NUMERIC_FEATURES
        if feature not in REMOVED_FEATURES
    ]

    train_df = load_training_sample()

    train_df = attach_training_graph_features(
        train_df
    )

    validation_df = load_validation_data()

    results = []

    for experiment_name, graph_features in EXPERIMENTS.items():

        metrics = run_experiment(
            experiment_name,
            graph_features,
            train_df,
            validation_df,
            base_numeric_features,
        )

        results.append(metrics)

    results_df = pd.DataFrame(results)

    RESULT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    summary_path = RESULT_DIR / "ablation_summary.csv"

    results_df.to_csv(
        summary_path,
        index=False,
    )

    print("\n" + "=" * 75)
    print("FINAL GRAPH FEATURE ABLATION COMPARISON")
    print("=" * 75)

    display_columns = [
        "experiment",
        "graph_feature_count",
        "average_precision",
        "threshold",
        "precision",
        "recall",
        "f1",
        "false_positives",
        "false_negatives",
        "total_alerts",
    ]

    print(
        results_df[display_columns].to_string(
            index=False,
            formatters={
                column: lambda value: f"{value:.6f}"
                for column in [
                    "average_precision",
                    "threshold",
                    "precision",
                    "recall",
                    "f1",
                ]
            },
        )
    )

    print("\nSummary saved:", summary_path)

    print(
        "\nTotal execution time:",
        f"{time.time() - start_time:.2f} seconds",
    )

    print("\nGraph feature ablation completed.")


if __name__ == "__main__":
    main()
