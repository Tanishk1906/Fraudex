
from pathlib import Path

import numpy as np
import pandas as pd


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Build transaction-level features for FraudEx.

    Input:
        Raw PaySim transaction DataFrame.

    Output:
        Feature-engineered DataFrame.
    """

    required_columns = [
        "step",
        "type",
        "amount",
        "oldbalanceOrg",
        "newbalanceOrig",
        "oldbalanceDest",
        "newbalanceDest",
        "nameOrig",
        "nameDest",
    ]

    missing_columns = set(required_columns) - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    features = df.copy()

    # 1. Transaction amount transformation
    features["log_amount"] = np.log1p(
        features["amount"].clip(lower=0)
    )

    # 2. Origin account balance movement
    features["origin_balance_change"] = (
        features["newbalanceOrig"]
        - features["oldbalanceOrg"]
    )

    # 3. Expected origin balance movement
    expected_origin_change = np.where(
        features["type"] == "CASH_IN",
        features["amount"],
        -features["amount"],
    )

    # 4. Origin balance discrepancy
    features["origin_balance_residual"] = (
        features["origin_balance_change"]
        - expected_origin_change
    )

    # 5. Origin balance consistency
    features["origin_balance_consistent"] = (
        features["origin_balance_residual"].abs() <= 0.01
    ).astype("int8")

    # 6. Destination balance movement
    features["destination_balance_change"] = (
        features["newbalanceDest"]
        - features["oldbalanceDest"]
    )

    # 7. Destination balance unchanged indicator
    features["destination_balance_unchanged"] = (
        features["destination_balance_change"].abs() <= 0.01
    ).astype("int8")

    # 8. Account identity information is reserved for graph analysis.
    # Do not feed account IDs directly into the initial tabular models.

    return features


if __name__ == "__main__":

    PROJECT_ROOT = Path(__file__).resolve().parents[2]
    DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "paysim.csv"

    print("=" * 70)
    print("FRAUDEX - FEATURE ENGINEERING TEST")
    print("=" * 70)

    df = pd.read_csv(DATASET_PATH)

    print(f"\nOriginal dataset shape: {df.shape}")

    engineered_df = build_features(df)

    print(f"Engineered dataset shape: {engineered_df.shape}")

    new_features = [
        "log_amount",
        "origin_balance_change",
        "origin_balance_residual",
        "origin_balance_consistent",
        "destination_balance_change",
        "destination_balance_unchanged",
    ]

    print("\nNew feature preview:")
    print(engineered_df[new_features].head())

    print("\nMissing values in new features:")
    print(engineered_df[new_features].isnull().sum())

    print("\nFeature engineering completed successfully!")
