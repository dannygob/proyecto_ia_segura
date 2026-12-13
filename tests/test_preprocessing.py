import pandas as pd

from app.ml.preprocessing import (
    build_cross_validation,
    build_feature_sets,
    build_preprocessing_pipeline,
    split_dataset,
)


def make_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "house_id": range(1, 801),
            "superficie": [50.0 + index % 30 for index in range(800)],
            "edad": [index % 20 for index in range(800)],
            "zona": ["centro" if index % 2 else "norte" for index in range(800)],
            "habitaciones": [1 + index % 5 for index in range(800)],
            "precio": [100000 + index * 100 for index in range(800)],
        }
    )


def test_final_test_is_reserved_before_preprocessing() -> None:
    frame = make_frame()
    development, test = split_dataset(frame)

    assert len(development) == 400
    assert len(test) == 400
    assert set(development["house_id"]).isdisjoint(set(test["house_id"]))


def test_five_folds_cover_development_indices() -> None:
    folds = build_cross_validation(1600)

    assert len(folds) == 5
    for fold in folds:
        assert set(fold["train_indices"]).isdisjoint(fold["validation_indices"])
        assert set(fold["train_indices"]) | set(fold["validation_indices"]) == set(range(1600))


def test_pipeline_fit_uses_only_development_statistics() -> None:
    frame = make_frame()
    development, test = split_dataset(frame)
    numeric, categorical, excluded = build_feature_sets(
        development.drop(columns=["precio"])
    )
    pipeline = build_preprocessing_pipeline(numeric, categorical)

    development_features = development.drop(
        columns=["precio", *excluded]
    )
    test_features = test.drop(columns=["precio", *excluded])
    pipeline.fit(development_features)

    numeric_median = pipeline.named_steps["preprocessor"].named_transformers_["numeric"].named_steps["imputer"].statistics_[0]
    assert numeric_median == development_features["superficie"].median()
    assert numeric_median != test_features["superficie"].median()
    assert pipeline.transform(test_features).shape[0] == len(test)

