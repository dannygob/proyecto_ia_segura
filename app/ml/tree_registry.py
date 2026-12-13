from dataclasses import dataclass
from typing import Callable

from sklearn.base import RegressorMixin
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.tree import DecisionTreeRegressor


@dataclass(frozen=True)
class TreeSpec:
    name: str
    parameters: dict[str, object]
    allowed_parameters: frozenset[str]
    factory: Callable[[], RegressorMixin]


def validate_tree_parameters(
    spec: TreeSpec,
    parameters: dict[str, object],
) -> dict[str, object]:
    unknown = set(parameters) - set(spec.allowed_parameters)
    if unknown:
        raise ValueError("Parametros no permitidos: " + ", ".join(sorted(unknown)))
    merged = dict(spec.parameters)
    merged.update(parameters)
    bounds = {
        "max_depth": (1, 30),
        "min_samples_leaf": (1, 100),
        "n_estimators": (10, 300),
    }
    for name, (low, high) in bounds.items():
        if name in merged:
            value = merged[name]
            if not isinstance(value, int) or isinstance(value, bool) or value < low or value > high:
                raise ValueError(f"{name} debe ser un entero entre {low} y {high}.")
    if "learning_rate" in merged:
        value = merged["learning_rate"]
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0 or float(value) > 1.0:
            raise ValueError("learning_rate debe ser mayor que cero y hasta 1.0.")
    return merged


def create_tree_estimator(
    spec: TreeSpec,
    parameters: dict[str, object] | None = None,
) -> RegressorMixin:
    merged = validate_tree_parameters(spec, parameters or {})
    return spec.factory(**merged)


TREE_REGISTRY: dict[str, TreeSpec] = {
    "decision_tree": TreeSpec(
        name="DecisionTreeRegressor",
        parameters={
            "max_depth": 8,
            "min_samples_leaf": 5,
            "random_state": 42,
        },
        allowed_parameters=frozenset({"max_depth", "min_samples_leaf"}),
        factory=lambda **parameters: DecisionTreeRegressor(**parameters),
    ),
    "random_forest": TreeSpec(
        name="RandomForestRegressor",
        parameters={
            "n_estimators": 200,
            "max_depth": 12,
            "min_samples_leaf": 3,
            "random_state": 42,
            "n_jobs": 1,
        },
        allowed_parameters=frozenset(
            {"n_estimators", "max_depth", "min_samples_leaf"}
        ),
        factory=lambda **parameters: RandomForestRegressor(**parameters),
    ),
    "gradient_boosting": TreeSpec(
        name="GradientBoostingRegressor",
        parameters={
            "n_estimators": 200,
            "learning_rate": 0.05,
            "max_depth": 3,
            "random_state": 42,
        },
        allowed_parameters=frozenset(
            {"n_estimators", "learning_rate", "max_depth"}
        ),
        factory=lambda **parameters: GradientBoostingRegressor(**parameters),
    ),
}
