import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import KFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


TARGET_COLUMN = "precio"
BUSINESS_ID_COLUMNS = ("house_id", "vivienda_id", "id")
RANDOM_SEED = 42


@dataclass(frozen=True)
class PartitionContract:
    random_seed: int
    test_size: int
    development_size: int
    cv_folds: int
    target: str
    excluded_columns: tuple[str, ...]
    note: str


def split_dataset(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    test_size: int | float = 400 if len(frame) >= 600 else max(1, int(round(len(frame) * 0.2)))
    development, test = train_test_split(
        frame,
        test_size=test_size,
        random_state=RANDOM_SEED,
        shuffle=True,
    )
    return development.reset_index(drop=True), test.reset_index(drop=True)


def build_cross_validation(development_size: int, n_splits: int = 5) -> list[dict[str, list[int]]]:
    effective_splits = min(n_splits, max(2, development_size))
    kfold = KFold(n_splits=effective_splits, shuffle=True, random_state=RANDOM_SEED)
    return [
        {"train_indices": train.tolist(), "validation_indices": validation.tolist()}
        for train, validation in kfold.split(np.arange(development_size))
    ]


def build_preprocessing_pipeline(
    numeric_columns: list[str],
    categorical_columns: list[str],
) -> Pipeline:
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    preprocessor = ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, numeric_columns),
            ("categorical", categorical_pipeline, categorical_columns),
        ],
        remainder="drop",
    )
    return Pipeline([("preprocessor", preprocessor)])


def build_feature_sets(
    frame: pd.DataFrame,
    target_column: str = TARGET_COLUMN,
) -> tuple[list[str], list[str], list[str]]:
    numeric_columns: list[str] = []
    categorical_columns: list[str] = []
    excluded_columns: list[str] = []
    for column in frame.columns:
        if column == target_column:
            continue
        if column.lower() in BUSINESS_ID_COLUMNS:
            excluded_columns.append(column)
            continue
        if pd.api.types.is_numeric_dtype(frame[column]):
            numeric_columns.append(column)
        else:
            categorical_columns.append(column)
    return numeric_columns, categorical_columns, excluded_columns


def write_partition_contract(
    development: pd.DataFrame,
    test: pd.DataFrame,
    folds: list[dict[str, list[int]]],
    excluded_columns: list[str],
    output_path: Path,
) -> None:
    contract = PartitionContract(
        random_seed=RANDOM_SEED,
        test_size=len(test),
        development_size=len(development),
        cv_folds=5,
        target=TARGET_COLUMN,
        excluded_columns=tuple(excluded_columns),
        note=(
            "Test final reservado. Viviendas independientes; cambiar a "
            "GroupKFold si hay entidades repetidas o TimeSeriesSplit si hay tiempo."
        ),
    )
    payload = {
        "contract": asdict(contract),
        "folds": folds,
    }
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
