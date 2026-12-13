import json
import sys
from pathlib import Path

import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.ml.metrics import regression_metrics  # noqa: E402
from app.ml.preprocessing import (  # noqa: E402
    build_feature_sets,
    build_preprocessing_pipeline,
    split_dataset,
)


REPORT_DIR = ROOT / "reports"
DATA_PATH = ROOT / "data" / "viviendas.csv"


def main() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    frame = pd.read_csv(DATA_PATH, sep=";", decimal=",")
    development, test = split_dataset(frame)
    numeric, categorical, excluded = build_feature_sets(
        development.drop(columns=["precio"])
    )
    development_features = development.drop(
        columns=["precio"] + excluded
    )
    test_features = test.drop(columns=["precio"] + excluded)

    preprocessor = build_preprocessing_pipeline(numeric, categorical)
    mlp = MLPRegressor(
        hidden_layer_sizes=(64, 32),
        activation="relu",
        solver="adam",
        max_iter=500,
        early_stopping=True,
        random_state=42,
    )
    pipeline = TransformedTargetRegressor(
        regressor=mlp,
        transformer=StandardScaler(),
    )

    from sklearn.pipeline import Pipeline

    full_pipeline = Pipeline(
        [
            ("preprocessor", preprocessor.named_steps["preprocessor"]),
            ("estimator", pipeline),
        ]
    )
    full_pipeline.fit(development_features, development["precio"])
    predicted = full_pipeline.predict(test_features)
    metrics = regression_metrics(test["precio"].to_numpy(), predicted)
    residual = test["precio"].to_numpy() - predicted
    result = {
        "model": "MLPRegressor",
        "selection": "elegido antes de abrir el test por validacion cruzada",
        "development_rows": len(development),
        "test_rows": len(test),
        "test_access_count": 1,
        "seed": 42,
        "metrics": metrics,
        "residual_summary": {
            "mean": float(residual.mean()),
            "min": float(residual.min()),
            "max": float(residual.max()),
        },
        "limitations": [
            "Datos sintéticos; no valida mercado inmobiliario real.",
            "No demuestra causalidad.",
            "El test no se vuelve a consultar para cambiar el modelo.",
        ],
    }
    (REPORT_DIR / "session15_final_test.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
