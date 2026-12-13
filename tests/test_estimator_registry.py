import pytest

from app.ml.estimator_registry import (
    ESTIMATOR_REGISTRY,
    create_estimator,
)
from app.ml.metrics import regression_metrics


def test_registry_contains_five_models() -> None:
    assert set(ESTIMATOR_REGISTRY) == {
        "dummy",
        "linear",
        "ridge",
        "lasso",
        "elasticnet",
    }


def test_unknown_parameter_is_rejected() -> None:
    with pytest.raises(ValueError, match="no permitidos"):
        create_estimator(
            ESTIMATOR_REGISTRY["ridge"],
            {"unknown": 1},
        )


def test_invalid_alpha_is_rejected() -> None:
    with pytest.raises(ValueError, match="alpha"):
        create_estimator(
            ESTIMATOR_REGISTRY["ridge"],
            {"alpha": 0},
        )


def test_invalid_l1_ratio_is_rejected() -> None:
    with pytest.raises(ValueError, match="l1_ratio"):
        create_estimator(
            ESTIMATOR_REGISTRY["elasticnet"],
            {"l1_ratio": 1.0},
        )


def test_metrics_include_signed_bias() -> None:
    metrics = regression_metrics(
        __import__("numpy").array([100.0, 200.0]),
        __import__("numpy").array([110.0, 210.0]),
    )
    assert metrics["bias"] == 10.0
