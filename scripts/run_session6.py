import json
import sys
from pathlib import Path

import pandas as pd
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import Pipeline


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.ml.metrics import regression_metrics  # noqa: E402
from app.ml.preprocessing import (  # noqa: E402
    RANDOM_SEED,
    build_feature_sets,
    build_preprocessing_pipeline,
)
from app.ml.tree_registry import (  # noqa: E402
    TREE_REGISTRY,
    create_tree_estimator,
)


REPORT_DIR = ROOT / "reports"
DATA_PATH = ROOT / "data" / "viviendas.csv"


def main() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    frame = pd.read_csv(DATA_PATH, sep=";", decimal=",")
    development = frame.iloc[:1600].copy()
    numeric_columns, categorical_columns, excluded_columns = build_feature_sets(
        development.drop(columns=["precio"])
    )
    features = development.drop(columns=["precio"] + excluded_columns)
    target = development["precio"]
    cv = KFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)

    comparison: dict[str, dict[str, object]] = {}
    for key, spec in TREE_REGISTRY.items():
        preprocessor = build_preprocessing_pipeline(
            numeric_columns,
            categorical_columns,
        )
        model = Pipeline(
            steps=[
                ("preprocessor", preprocessor.named_steps["preprocessor"]),
                ("estimator", create_tree_estimator(spec)),
            ]
        )
        predicted = cross_val_predict(
            model,
            features,
            target,
            cv=cv,
            n_jobs=1,
        )
        comparison[key] = {
            "name": spec.name,
            "parameters": spec.parameters,
            **regression_metrics(target.to_numpy(), predicted),
        }

    (REPORT_DIR / "session6_comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(comparison, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
