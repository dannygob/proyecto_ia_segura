import pytest

from app.ml.tree_registry import (
    TREE_REGISTRY,
    create_tree_estimator,
)


def test_tree_registry_contains_three_models() -> None:
    assert set(TREE_REGISTRY) == {
        "decision_tree",
        "random_forest",
        "gradient_boosting",
    }


def test_unknown_tree_parameter_is_rejected() -> None:
    with pytest.raises(ValueError, match="no permitidos"):
        create_tree_estimator(
            TREE_REGISTRY["decision_tree"],
            {"criterion": "absolute_error"},
        )


def test_invalid_tree_depth_is_rejected() -> None:
    with pytest.raises(ValueError, match="entero"):
        create_tree_estimator(
            TREE_REGISTRY["decision_tree"],
            {"max_depth": 0},
        )


def test_invalid_learning_rate_is_rejected() -> None:
    with pytest.raises(ValueError, match="learning_rate"):
        create_tree_estimator(
            TREE_REGISTRY["gradient_boosting"],
            {"learning_rate": 0},
        )
