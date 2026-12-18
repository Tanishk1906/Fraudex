
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]

ARTIFACT_DIR = (
    PROJECT_ROOT
    / "ml"
    / "training"
    / "artifacts"
)

MODEL_PATH = ARTIFACT_DIR / "xgboost_no_engineered.joblib"

PREPROCESSOR_PATH = (
    ARTIFACT_DIR
    / "xgboost_no_engineered_preprocessor.joblib"
)

FRAUD_THRESHOLD = 0.933448


class PredictionService:
    """
    Loads the trained FraudEx model and generates
    transaction-level fraud predictions.
    """

    def __init__(self):
        self.model = None
        self.preprocessor = None

    def load_artifacts(self):
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Model artifact not found: {MODEL_PATH}"
            )

        if not PREPROCESSOR_PATH.exists():
            raise FileNotFoundError(
                f"Preprocessor artifact not found: "
                f"{PREPROCESSOR_PATH}"
            )

        self.model = joblib.load(MODEL_PATH)

        self.preprocessor = joblib.load(
            PREPROCESSOR_PATH
        )

        expected_features = [
            "step",
            "amount",
            "log_amount",
            "oldbalanceOrg",
            "newbalanceOrig",
            "oldbalanceDest",
            "newbalanceDest",
            "type",
        ]

        actual_features = list(
            self.preprocessor.feature_names_in_
        )

        if actual_features != expected_features:
            raise ValueError(
                "Preprocessor feature contract mismatch."
            )

        if self.model.n_features_in_ != 12:
            raise ValueError(
                "Unexpected XGBoost input dimensions."
            )

    def predict(self, transaction):
        if self.model is None or self.preprocessor is None:
            raise RuntimeError(
                "Prediction artifacts have not been loaded."
            )

        transaction_data = transaction.model_dump()

        transaction_data["log_amount"] = float(
            np.log1p(
                max(transaction_data["amount"], 0)
            )
        )

        feature_columns = [
            "step",
            "amount",
            "log_amount",
            "oldbalanceOrg",
            "newbalanceOrig",
            "oldbalanceDest",
            "newbalanceDest",
            "type",
        ]

        input_df = pd.DataFrame(
            [transaction_data],
            columns=feature_columns,
        )

        processed = self.preprocessor.transform(
            input_df
        )

        fraud_probability = float(
            self.model.predict_proba(processed)[0, 1]
        )

        prediction = (
            "FRAUD"
            if fraud_probability >= FRAUD_THRESHOLD
            else "LEGITIMATE"
        )

        return {
            "fraud_probability": fraud_probability,
            "threshold": FRAUD_THRESHOLD,
            "prediction": prediction,
            "is_flagged": prediction == "FRAUD",
        }


prediction_service = PredictionService()
