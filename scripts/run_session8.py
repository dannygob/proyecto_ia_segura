import json
import sys
from pathlib import Path

import pandas as pd
import numpy as np
from scipy.stats import loguniform
from sklearn.linear_model import Ridge
from sklearn.model_selection import (
    KFold,
    RandomizedSearchCV,
    cross_val_predict,
    learning_curve,
)
from sklearn.pipeline import Pipeline


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.ml.diagnostics import residual_diagnostic, write_diagnostic  # noqa: E402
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
    test = frame.iloc[1600:].copy()
    numeric_columns, categorical_columns, excluded_columns = build_feature_sets(
        development.drop(columns=["precio"])
    )
    features = development.drop(columns=["precio"] + excluded_columns)
    target = development["precio"]

    preprocessor = build_preprocessing_pipeline(
        numeric_columns,
        categorical_columns,
    )
    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor.named_steps["preprocessor"]),
            ("ridge", Ridge()),
        ]
    )
    cv = KFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)
    search = RandomizedSearchCV(
        pipeline,
        param_distributions={"ridge__alpha": loguniform(1e-2, 1e2)},
        n_iter=6,
        scoring="neg_mean_absolute_error",
        cv=cv,
        random_state=RANDOM_SEED,
        n_jobs=1,
        refit=True,
    )
    search.fit(features, target)
    candidate_metrics = {
        str(index): {
            "alpha": float(params["ridge__alpha"]),
            "mae_negative_scorer": float(score),
        }
        for index, (params, score) in enumerate(
            zip(search.cv_results_["params"], search.cv_results_["mean_test_score"])
        )
    }
    (REPORT_DIR / "session8_search.json").write_text(
        json.dumps(
            {
                "candidates": 6,
                "folds": 5,
                "random_seed": RANDOM_SEED,
                "test_rows_reserved": len(test),
                "test_accessed": False,
                "candidate_metrics": candidate_metrics,
                "best_alpha": float(search.best_params_["ridge__alpha"]),
                "best_mae": float(-search.best_score_),
                "direction": "menor MAE",
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    predicted = cross_val_predict(search.best_estimator_, features, target, cv=cv)
    metrics = regression_metrics(target.to_numpy(), predicted)
    (REPORT_DIR / "session8_metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_diagnostic(
        REPORT_DIR / "session8_residuals.json",
        residual_diagnostic(target.to_numpy(), predicted),
    )
    train_sizes, train_scores, validation_scores = learning_curve(
        search.best_estimator_,
        features,
        target,
        train_sizes=np.linspace(0.1, 1.0, 5),
        cv=cv,
        scoring="neg_mean_absolute_error",
        n_jobs=1,
    )
    (REPORT_DIR / "session8_learning_curve.json").write_text(
        json.dumps(
            {
                "train_sizes": train_sizes.tolist(),
                "train_mae_mean": (-train_scores.mean(axis=1)).tolist(),
                "train_mae_std": train_scores.std(axis=1).tolist(),
                "validation_mae_mean": (-validation_scores.mean(axis=1)).tolist(),
                "validation_mae_std": validation_scores.std(axis=1).tolist(),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "test_reserved": len(test),
                "best_alpha": search.best_params_["ridge__alpha"],
                "best_mae": -search.best_score_,
                "metrics": metrics,
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
