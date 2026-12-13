import pytest

from app.ml.sensitive_registry import (
    SENSITIVE_REGISTRY,
    create_sensitive_estimator,
)


def test_sensitive_registry_contains_three_models() -> None:
    assert set(SENSITIVE_REGISTRY) == {"knn", "svr", "mlp"}


def test_unknown_sensitive_parameter_is_rejected() -> None:
    with pytest.raises(ValueError, match="no permitidos"):
        create_sensitive_estimator(
            SENSITIVE_REGISTRY["knn"],
            {"algorithm": "brute"},
        )


def test_invalid_neighbors_is_rejected() -> None:
    with pytest.raises(ValueError, match="n_neighbors"):
        create_sensitive_estimator(
            SENSITIVE_REGISTRY["knn"],
            {"n_neighbors": 0},
        )


def test_invalid_svr_epsilon_is_rejected() -> None:
    with pytest.raises(ValueError, match="epsilon"):
        create_sensitive_estimator(
            SENSITIVE_REGISTRY["svr"],
            {"epsilon": -1},
        )
