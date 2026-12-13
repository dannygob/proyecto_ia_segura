import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.ml.preprocessing import (  # noqa: E402
    TARGET_COLUMN,
    build_cross_validation,
    build_feature_sets,
    build_preprocessing_pipeline,
    split_dataset,
    write_partition_contract,
)
DATA_PATH = ROOT / "data" / "viviendas.csv"
REPORT_DIR = ROOT / "reports"


def build_eda(frame: pd.DataFrame) -> dict:
    excluded = {"house_id", "vivienda_id", "id", TARGET_COLUMN}
    numeric = [
        column
        for column in frame.select_dtypes(include="number").columns
        if column not in excluded
    ]
    categorical = [
        column
        for column in frame.select_dtypes(exclude="number").columns
        if column not in excluded
    ]
    return {
        "row_count": len(frame),
        "column_count": len(frame.columns),
        "missing_counts": {
            column: int(count)
            for column, count in frame.isna().sum().items()
        },
        "numeric_summary": frame[numeric].describe().to_dict(),
        "categorical_counts": {
            column: frame[column].value_counts(dropna=False).to_dict()
            for column in categorical
        },
        "correlations_with_price": (
            frame[numeric + [TARGET_COLUMN]]
            .corr(numeric_only=True)[TARGET_COLUMN]
            .drop(labels=[TARGET_COLUMN])
            .to_dict()
            if TARGET_COLUMN in frame.columns
            else {}
        ),
        "notes": [
            "EDA calculada solo para exploracion; no ajusta transformaciones.",
            "house_id excluido de features.",
        ],
    }


def main() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    frame = pd.read_csv(DATA_PATH, sep=";", decimal=",")
    eda = build_eda(frame)
    (REPORT_DIR / "eda_session4.json").write_text(
        json.dumps(eda, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    development, test = split_dataset(frame)
    numeric_columns, categorical_columns, excluded_columns = build_feature_sets(
        frame.drop(columns=[TARGET_COLUMN])
    )
    folds = build_cross_validation(len(development))
    write_partition_contract(
        development,
        test,
        folds,
        excluded_columns,
        REPORT_DIR / "partition_contract.json",
    )

    pipeline = build_preprocessing_pipeline(
        numeric_columns,
        categorical_columns,
    )
    development_features = development.drop(
        columns=[TARGET_COLUMN] + excluded_columns
    )
    test_features = test.drop(
        columns=[TARGET_COLUMN] + excluded_columns
    )
    pipeline.fit(development_features)
    transformed = pipeline.transform(test_features)

    summary = {
        "development_rows": len(development),
        "test_rows": len(test),
        "fold_count": len(folds),
        "numeric_columns": numeric_columns,
        "categorical_columns": categorical_columns,
        "excluded_columns": excluded_columns,
        "transformed_shape": list(transformed.shape),
    }
    (REPORT_DIR / "preprocessing_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
