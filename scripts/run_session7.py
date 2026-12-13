import json
import sys
import warnings
from pathlib import Path

import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.compose import TransformedTargetRegressor
from sklearn.preprocessing import StandardScaler


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.ml.metrics import regression_metrics  # noqa: E402
from app.ml.preprocessing import (  # noqa: E402
    RANDOM_SEED,
    build_feature_sets,
    build_preprocessing_pipeline,
)
from app.ml.sensitive_registry import (  # noqa: E402
    SENSITIVE_REGISTRY,
    create_sensitive_estimator,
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
    convergence: dict[str, dict[str, object]] = {}
    for key, spec in SENSITIVE_REGISTRY.items():
        preprocessor = build_preprocessing_pipeline(
            numeric_columns,
            categorical_columns,
        )
        estimator = create_sensitive_estimator(spec)
        if key in {"svr", "mlp"}:
            estimator = TransformedTargetRegressor(
                regressor=estimator,
                transformer=StandardScaler(),
            )
        model = Pipeline(
            steps=[
                ("preprocessor", preprocessor.named_steps["preprocessor"]),
                ("estimator", estimator),
            ]
        )
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ConvergenceWarning)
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
        convergence[key] = {
            "warnings": [
                str(warning.message)
                for warning in caught
                if issubclass(warning.category, ConvergenceWarning)
            ],
            "converged": not any(
                issubclass(warning.category, ConvergenceWarning)
                for warning in caught
            ),
        }

    (REPORT_DIR / "session7_comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (REPORT_DIR / "session7_convergence.json").write_text(
        json.dumps(convergence, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(comparison, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
