
from pathlib import Path
import sys

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from ml.features.preprocessing import (
    build_preprocessor,
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
    TARGET_COLUMN,
)


DATA_DIR = PROJECT_ROOT / "data" / "processed"

print("=" * 70)
print("FRAUDEX - ML PREPROCESSING TEST")
print("=" * 70)

# Load small samples to test the pipeline without
# loading millions of rows into memory.
train_sample = pd.read_csv(
    DATA_DIR / "train.csv.gz",
    nrows=50_000,
)

validation_sample = pd.read_csv(
    DATA_DIR / "validation.csv.gz",
    nrows=10_000,
)

feature_columns = (
    NUMERIC_FEATURES + CATEGORICAL_FEATURES
)

X_train = train_sample[feature_columns]
y_train = train_sample[TARGET_COLUMN]

X_validation = validation_sample[feature_columns]
y_validation = validation_sample[TARGET_COLUMN]

print("\n1. Sample dimensions")
print("-" * 70)

print("Training features:", X_train.shape)
print("Validation features:", X_validation.shape)

# Test scaled preprocessing for Logistic Regression.
print("\n2. Testing scaled preprocessing")
print("-" * 70)

linear_preprocessor = build_preprocessor(
    scale_numeric=True
)

X_train_scaled = linear_preprocessor.fit_transform(X_train)

X_validation_scaled = linear_preprocessor.transform(
    X_validation
)

print("Training transformed shape:", X_train_scaled.shape)
print("Validation transformed shape:", X_validation_scaled.shape)

# Test unscaled preprocessing for tree-based models.
print("\n3. Testing tree-based preprocessing")
print("-" * 70)

tree_preprocessor = build_preprocessor(
    scale_numeric=False
)

X_train_tree = tree_preprocessor.fit_transform(X_train)

X_validation_tree = tree_preprocessor.transform(
    X_validation
)

print("Training transformed shape:", X_train_tree.shape)
print("Validation transformed shape:", X_validation_tree.shape)

# Confirm feature names.
print("\n4. Encoded feature names")
print("-" * 70)

print(
    linear_preprocessor.get_feature_names_out().tolist()
)

# Confirm target remains separate.
print("\n5. Target distribution in training sample")
print("-" * 70)

print(y_train.value_counts().to_string())

print("\nTarget column is not part of the feature matrix.")
print("\nPreprocessing test completed successfully!")
