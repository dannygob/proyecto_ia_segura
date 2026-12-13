from dataclasses import dataclass
from typing import Callable

from sklearn.base import RegressorMixin
from sklearn.neighbors import KNeighborsRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.svm import SVR


@dataclass(frozen=True)
class SensitiveSpec:
    name: str
    parameters: dict[str, object]
    allowed_parameters: frozenset[str]
    factory: Callable[[], RegressorMixin]


def validate_sensitive_parameters(
    spec: SensitiveSpec,
    parameters: dict[str, object],
) -> dict[str, object]:
    unknown = set(parameters) - set(spec.allowed_parameters)
    if unknown:
        raise ValueError("Parametros no permitidos: " + ", ".join(sorted(unknown)))
    merged = dict(spec.parameters)
    merged.update(parameters)
    if "n_neighbors" in merged:
        value = merged["n_neighbors"]
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0 or value > 200:
            raise ValueError("n_neighbors debe ser un entero entre 1 y 200.")
    if "weights" in merged and merged["weights"] not in {"uniform", "distance"}:
        raise ValueError("weights debe ser uniform o distance.")
    if "metric" in merged and merged["metric"] not in {"minkowski", "euclidean", "manhattan"}:
        raise ValueError("metric debe ser minkowski, euclidean o manhattan.")
    if "p" in parameters and merged.get("metric", "minkowski") != "minkowski":
        raise ValueError("p solo aplica cuando metric es minkowski.")
    if "p" in merged:
        p_val = merged["p"]
        if not isinstance(p_val, int) or isinstance(p_val, bool) or p_val not in {1, 2}:
            raise ValueError("p debe ser 1 o 2.")
    if "C" in merged:
        value = merged["C"]
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0 or float(value) > 10_000:
            raise ValueError("C debe ser mayor que cero y hasta 10000.")
    if "epsilon" in merged:
        value = merged["epsilon"]
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0 or float(value) > 1_000:
            raise ValueError("epsilon debe ser cero o positivo (hasta 1000).")
    if "kernel" in merged and merged["kernel"] not in {"rbf", "linear", "poly"}:
        raise ValueError("kernel no permitido.")
    if "gamma" in parameters and merged.get("kernel") == "linear":
        raise ValueError("gamma no aplica cuando el kernel es linear.")
    if "gamma" in merged and merged["gamma"] not in {"scale", "auto"}:
        if (
            not isinstance(merged["gamma"], (int, float))
            or isinstance(merged["gamma"], bool)
            or float(merged["gamma"]) <= 0
        ):
            raise ValueError("gamma debe ser scale, auto o numerico positivo.")
    if merged.get("kernel") == "linear" and "gamma" in merged:
        merged["gamma"] = "scale"
    if "hidden_layer_sizes" in merged:
        layers = merged["hidden_layer_sizes"]
        if isinstance(layers, list):
            layers = tuple(layers)
        if (
            not isinstance(layers, tuple)
            or not 1 <= len(layers) <= 3
            or any(not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= 128 for n in layers)
        ):
            raise ValueError("hidden_layer_sizes debe tener 1 a 3 capas de 1 a 128 neuronas.")
        merged["hidden_layer_sizes"] = layers
    if "activation" in merged and merged["activation"] not in {"relu", "tanh", "logistic"}:
        raise ValueError("activation debe ser relu, tanh o logistic.")
    if "solver" in merged and merged["solver"] not in {"adam", "lbfgs", "sgd"}:
        raise ValueError("solver debe ser adam, lbfgs o sgd.")
    if "alpha" in merged:
        alpha = merged["alpha"]
        if not isinstance(alpha, (int, float)) or isinstance(alpha, bool) or float(alpha) <= 0:
            raise ValueError("alpha debe ser mayor que cero.")
    if "learning_rate_init" in parameters and merged.get("solver") == "lbfgs":
        raise ValueError("learning_rate_init no aplica con solver lbfgs.")
    if "learning_rate_init" in merged:
        lr = merged["learning_rate_init"]
        if not isinstance(lr, (int, float)) or isinstance(lr, bool) or not 0 < float(lr) <= 1.0:
            raise ValueError("learning_rate_init debe estar entre 0 y 1.")
    if "max_iter" in merged:
        value = merged["max_iter"]
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0 or value > 1000:
            raise ValueError("max_iter debe ser un entero entre 1 y 1000.")
    if "early_stopping" in merged and not isinstance(merged["early_stopping"], bool):
        raise ValueError("early_stopping debe ser booleano.")
    return merged


def create_sensitive_estimator(
    spec: SensitiveSpec,
    parameters: dict[str, object] | None = None,
) -> RegressorMixin:
    merged = validate_sensitive_parameters(spec, parameters or {})
    return spec.factory(**merged)


SENSITIVE_REGISTRY: dict[str, SensitiveSpec] = {
    "knn": SensitiveSpec(
        name="KNeighborsRegressor",
        parameters={"n_neighbors": 5, "weights": "distance", "metric": "minkowski", "p": 2},
        allowed_parameters=frozenset({"n_neighbors", "weights", "metric", "p"}),
        factory=lambda **parameters: KNeighborsRegressor(**parameters),
    ),
    "svr": SensitiveSpec(
        name="SVR",
        parameters={"kernel": "rbf", "C": 100.0, "epsilon": 0.1, "gamma": "scale"},
        allowed_parameters=frozenset({"kernel", "C", "epsilon", "gamma"}),
        factory=lambda **parameters: SVR(**parameters),
    ),
    "mlp": SensitiveSpec(
        name="MLPRegressor",
        parameters={
            "hidden_layer_sizes": (64, 32),
            "activation": "relu",
            "solver": "adam",
            "alpha": 0.0001,
            "learning_rate_init": 0.001,
            "max_iter": 500,
            "early_stopping": True,
            "random_state": 42,
        },
        allowed_parameters=frozenset(
            {
                "hidden_layer_sizes",
                "activation",
                "solver",
                "alpha",
                "learning_rate_init",
                "max_iter",
                "early_stopping",
            }
        ),
        factory=lambda **parameters: MLPRegressor(**parameters),
    ),
}
