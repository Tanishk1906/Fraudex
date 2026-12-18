from pathlib import Path
import sys

import joblib
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

ARTIFACT_DIR = PROJECT_ROOT / "ml" / "training" / "artifacts"


def main():

    print("=" * 75)
    print("FRAUDEX - RANDOM FOREST FEATURE IMPORTANCE")
    print("=" * 75)

    print("\n1. Loading Random Forest artifacts...")

    model = joblib.load(
        ARTIFACT_DIR / "random_forest.joblib"
    )

    preprocessor = joblib.load(
        ARTIFACT_DIR / "random_forest_preprocessor.joblib"
    )

    feature_names = preprocessor.get_feature_names_out()

    importances = model.feature_importances_

    importance_df = pd.DataFrame({
        "feature": feature_names,
        "importance": importances,
    })

    importance_df = importance_df.sort_values(
        by="importance",
        ascending=False,
    )

    print("\n2. Feature importance ranking")
    print("-" * 75)

    print(
        importance_df.to_string(
            index=False,
            formatters={
                "importance": lambda x: f"{x:.6f}"
            },
        )
    )

    print("\n3. Top five features")
    print("-" * 75)

    for _, row in importance_df.head(5).iterrows():

        print(
            f"{row['feature']:<45}"
            f"{row['importance']:.6f}"
        )

    print("\n4. Balance-related feature contribution")
    print("-" * 75)

    balance_mask = importance_df["feature"].str.contains(
        "balance",
        case=False,
        regex=False,
    )

    balance_importance = importance_df.loc[
        balance_mask,
        "importance",
    ].sum()

    print(
        f"Combined balance-feature importance: "
        f"{balance_importance:.6f}"
    )

    print("\nFeature importance analysis completed!")


if __name__ == "__main__":
    main()