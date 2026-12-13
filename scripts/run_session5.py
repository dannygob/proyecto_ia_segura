import json
import sys
import warnings
from pathlib import Path

import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import Pipeline


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.ml.estimator_registry import (  # noqa: E402
    ESTIMATOR_REGISTRY,
    create_estimator,
)
from app.ml.metrics import regression_metrics  # noqa: E402
from app.ml.preprocessing import (  # noqa: E402
    RANDOM_SEED,
    build_feature_sets,
    build_preprocessing_pipeline,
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
    features = development.drop(
        columns=["precio"] + excluded_columns
    )
    target = development["precio"]

    cv = KFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)
    comparison: dict[str, dict[str, object]] = {}
    coefficients: dict[str, dict[str, float]] = {}
    convergence: dict[str, dict[str, object]] = {}

    for key, spec in ESTIMATOR_REGISTRY.items():
        preprocessor = build_preprocessing_pipeline(
            numeric_columns,
            categorical_columns,
        )
        model = Pipeline(
            steps=[
                ("preprocessor", preprocessor.named_steps["preprocessor"]),
                ("estimator", create_estimator(spec)),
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
        metrics = regression_metrics(target.to_numpy(), predicted)
        comparison[key] = {
            "name": spec.name,
            "parameters": spec.parameters,
            **metrics,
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

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            model.fit(features, target)
        estimator = model.named_steps["estimator"]
        if hasattr(estimator, "coef_"):
            names = model.named_steps["preprocessor"].get_feature_names_out()
            coefficients[key] = {
                str(name): float(value)
                for name, value in zip(names, estimator.coef_)
            }

    (REPORT_DIR / "session5_comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (REPORT_DIR / "session5_coefficients.json").write_text(
        json.dumps(coefficients, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (REPORT_DIR / "session5_convergence.json").write_text(
        json.dumps(convergence, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(comparison, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
