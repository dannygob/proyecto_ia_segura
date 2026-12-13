from dataclasses import dataclass
from typing import Callable

from sklearn.base import RegressorMixin
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import ElasticNet, Lasso, LinearRegression, Ridge


@dataclass(frozen=True)
class EstimatorSpec:
    name: str
    parameters: dict[str, object]
    allowed_parameters: frozenset[str]
    factory: Callable[[], RegressorMixin]


def validate_parameters(
    spec: EstimatorSpec,
    parameters: dict[str, object],
) -> dict[str, object]:
    unknown = set(parameters) - set(spec.allowed_parameters)
    if unknown:
        raise ValueError(
            "Parametros no permitidos: " + ", ".join(sorted(unknown))
        )
    merged = dict(spec.parameters)
    merged.update(parameters)

    if "alpha" in merged:
        alpha = merged["alpha"]
        if not isinstance(alpha, (int, float)) or isinstance(alpha, bool):
            raise ValueError("alpha debe ser numerico.")
        if alpha <= 0 or alpha > 1_000_000:
            raise ValueError("alpha debe ser mayor que cero y menor o igual a 1000000.")
    if "l1_ratio" in merged:
        l1_ratio = merged["l1_ratio"]
        if not isinstance(l1_ratio, (int, float)) or isinstance(l1_ratio, bool):
            raise ValueError("l1_ratio debe ser numerico.")
        if not 0 < float(l1_ratio) < 1:
            raise ValueError("l1_ratio debe estar entre cero y uno.")
    if "max_iter" in merged:
        max_iter = merged["max_iter"]
        if not isinstance(max_iter, int) or isinstance(max_iter, bool) or not 100 <= max_iter <= 20_000:
            raise ValueError("max_iter debe ser un entero entre 100 y 20000.")
    if "strategy" in merged:
        if merged["strategy"] not in {"mean", "median"}:
            raise ValueError("Estrategia Dummy no permitida.")
    return merged


def create_estimator(
    spec: EstimatorSpec,
    parameters: dict[str, object] | None = None,
) -> RegressorMixin:
    merged = validate_parameters(spec, parameters or {})
    return spec.factory(**merged)


ESTIMATOR_REGISTRY: dict[str, EstimatorSpec] = {
    "dummy": EstimatorSpec(
        name="DummyRegressor",
        parameters={"strategy": "mean"},
        allowed_parameters=frozenset({"strategy"}),
        factory=lambda **parameters: DummyRegressor(**parameters),
    ),
    "linear": EstimatorSpec(
        name="LinearRegression",
        parameters={},
        allowed_parameters=frozenset(),
        factory=lambda **parameters: LinearRegression(**parameters),
    ),
    "ridge": EstimatorSpec(
        name="Ridge",
        parameters={"alpha": 1.0},
        allowed_parameters=frozenset({"alpha"}),
        factory=lambda **parameters: Ridge(**parameters),
    ),
    "lasso": EstimatorSpec(
        name="Lasso",
        parameters={"alpha": 1000.0, "max_iter": 5000},
        allowed_parameters=frozenset({"alpha", "max_iter"}),
        factory=lambda **parameters: Lasso(**parameters),
    ),
    "elasticnet": EstimatorSpec(
        name="ElasticNet",
        parameters={
            "alpha": 1000.0,
            "l1_ratio": 0.5,
            "max_iter": 5000,
        },
        allowed_parameters=frozenset({"alpha", "l1_ratio", "max_iter"}),
        factory=lambda **parameters: ElasticNet(**parameters),
    ),
}

