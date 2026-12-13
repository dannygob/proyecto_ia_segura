from dataclasses import dataclass
from typing import Any, Callable

import numpy as np
from sklearn.base import RegressorMixin
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import HuberRegressor, Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import (
    OneHotEncoder,
    PolynomialFeatures,
    SplineTransformer,
    StandardScaler,
)


@dataclass(frozen=True)
class ExtensionSpec:
    name: str
    parameters: dict[str, Any]
    allowed_parameters: frozenset[str]
    pipeline_factory: Callable[..., Pipeline]


def validate_extension_parameters(
    spec: ExtensionSpec,
    parameters: dict[str, Any],
) -> dict[str, Any]:
    unknown = set(parameters) - set(spec.allowed_parameters)
    if unknown:
        raise ValueError("Parametros no permitidos: " + ", ".join(sorted(unknown)))
    merged = dict(spec.parameters)
    merged.update(parameters)

    if "degree" in merged:
        val = merged["degree"]
        if not isinstance(val, int) or isinstance(val, bool) or not 2 <= val <= 4:
            raise ValueError("degree debe ser un entero entre 2 y 4.")
    if "n_knots" in merged:
        val = merged["n_knots"]
        if not isinstance(val, int) or isinstance(val, bool) or not 3 <= val <= 12:
            raise ValueError("n_knots debe ser un entero entre 3 y 12.")
    if "alpha" in merged:
        val = merged["alpha"]
        if not isinstance(val, (int, float)) or isinstance(val, bool) or float(val) <= 0 or float(val) > 1_000_000:
            raise ValueError("alpha debe ser mayor que cero y hasta 1000000.")
    if "epsilon" in merged:
        val = merged["epsilon"]
        if not isinstance(val, (int, float)) or isinstance(val, bool) or float(val) <= 1.0 or float(val) > 10.0:
            raise ValueError("epsilon en HuberRegressor debe ser mayor que 1.0 y hasta 10.0.")
    if "max_iter" in merged:
        val = merged["max_iter"]
        if not isinstance(val, int) or isinstance(val, bool) or not 50 <= val <= 500:
            raise ValueError("max_iter debe ser un entero entre 50 y 500.")
    if "learning_rate" in merged:
        val = merged["learning_rate"]
        if not isinstance(val, (int, float)) or isinstance(val, bool) or not 0 < float(val) <= 1.0:
            raise ValueError("learning_rate debe ser mayor que cero y hasta 1.0.")
    if "max_depth" in merged and merged["max_depth"] is not None:
        val = merged["max_depth"]
        if not isinstance(val, int) or isinstance(val, bool) or not 2 <= val <= 20:
            raise ValueError("max_depth debe ser un entero entre 2 y 20.")
    return merged


def _build_polynomial_ridge_pipeline(
    numeric_columns: list[str],
    categorical_columns: list[str],
    degree: int = 2,
    alpha: float = 10.0,
) -> Pipeline:
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("poly", PolynomialFeatures(degree=degree, include_bias=False)),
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
    return Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("estimator", Ridge(alpha=alpha)),
        ]
    )


def _build_spline_ridge_pipeline(
    numeric_columns: list[str],
    categorical_columns: list[str],
    n_knots: int = 5,
    degree: int = 3,
    alpha: float = 1.0,
) -> Pipeline:
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("spline", SplineTransformer(n_knots=n_knots, degree=degree, include_bias=False)),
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
    return Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("estimator", Ridge(alpha=alpha)),
        ]
    )


def _build_standard_preprocessor(
    numeric_columns: list[str],
    categorical_columns: list[str],
) -> ColumnTransformer:
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, numeric_columns),
            ("categorical", categorical_pipeline, categorical_columns),
        ],
        remainder="drop",
    )


def _build_log_target_ridge_pipeline(
    numeric_columns: list[str],
    categorical_columns: list[str],
    alpha: float = 1.0,
) -> Pipeline:
    preprocessor = _build_standard_preprocessor(numeric_columns, categorical_columns)
    regressor: RegressorMixin = TransformedTargetRegressor(
        regressor=Ridge(alpha=alpha),
        func=np.log1p,
        inverse_func=np.expm1,
    )
    return Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("estimator", regressor),
        ]
    )


def _build_huber_pipeline(
    numeric_columns: list[str],
    categorical_columns: list[str],
    epsilon: float = 1.35,
    alpha: float = 0.0001,
) -> Pipeline:
    preprocessor = _build_standard_preprocessor(numeric_columns, categorical_columns)
    return Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("estimator", HuberRegressor(epsilon=epsilon, alpha=alpha, max_iter=500)),
        ]
    )


def _build_hist_gb_pipeline(
    numeric_columns: list[str],
    categorical_columns: list[str],
    max_iter: int = 200,
    learning_rate: float = 0.05,
    max_depth: int = 6,
) -> Pipeline:
    preprocessor = _build_standard_preprocessor(numeric_columns, categorical_columns)
    return Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "estimator",
                HistGradientBoostingRegressor(
                    max_iter=max_iter,
                    learning_rate=learning_rate,
                    max_depth=max_depth,
                    random_state=42,
                ),
            ),
        ]
    )


EXTENSION_REGISTRY: dict[str, ExtensionSpec] = {
    "polynomial_ridge": ExtensionSpec(
        name="Polynomial + Ridge",
        parameters={"degree": 2, "alpha": 10.0},
        allowed_parameters=frozenset({"degree", "alpha"}),
        pipeline_factory=_build_polynomial_ridge_pipeline,
    ),
    "log_target_ridge": ExtensionSpec(
        name="Log-Target Ridge (log1p)",
        parameters={"alpha": 1.0},
        allowed_parameters=frozenset({"alpha"}),
        pipeline_factory=_build_log_target_ridge_pipeline,
    ),
    "spline_ridge": ExtensionSpec(
        name="SplineTransformer + Ridge",
        parameters={"n_knots": 5, "degree": 3, "alpha": 1.0},
        allowed_parameters=frozenset({"n_knots", "degree", "alpha"}),
        pipeline_factory=_build_spline_ridge_pipeline,
    ),
    "huber": ExtensionSpec(
        name="HuberRegressor",
        parameters={"epsilon": 1.35, "alpha": 0.0001},
        allowed_parameters=frozenset({"epsilon", "alpha"}),
        pipeline_factory=_build_huber_pipeline,
    ),
    "hist_gradient_boosting": ExtensionSpec(
        name="HistGradientBoostingRegressor",
        parameters={"max_iter": 200, "learning_rate": 0.05, "max_depth": 6},
        allowed_parameters=frozenset({"max_iter", "learning_rate", "max_depth"}),
        pipeline_factory=_build_hist_gb_pipeline,
    ),
}


def create_extension_pipeline(
    algorithm: str,
    parameters: dict[str, Any] | None,
    numeric_columns: list[str],
    categorical_columns: list[str],
) -> tuple[Pipeline, dict[str, Any]]:
    spec = EXTENSION_REGISTRY[algorithm]
    validated = validate_extension_parameters(spec, parameters or {})
    pipeline = spec.pipeline_factory(
        numeric_columns=numeric_columns,
        categorical_columns=categorical_columns,
        **validated,
    )
    return pipeline, validated
