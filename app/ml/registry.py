from typing import Any

from sklearn.compose import TransformedTargetRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.ml.estimator_registry import (
    ESTIMATOR_REGISTRY,
    create_estimator,
    validate_parameters,
)
from app.ml.extensions_registry import (
    EXTENSION_REGISTRY,
    create_extension_pipeline,
    validate_extension_parameters,
)
from app.ml.preprocessing import build_preprocessing_pipeline
from app.ml.sensitive_registry import (
    SENSITIVE_REGISTRY,
    create_sensitive_estimator,
    validate_sensitive_parameters,
)
from app.ml.tree_registry import (
    TREE_REGISTRY,
    create_tree_estimator,
    validate_tree_parameters,
)


TARGET_SCALED_ALGORITHMS = frozenset({"svr", "mlp"})


ALGORITHM_CATALOG: list[dict[str, Any]] = [
    {
        "id": "dummy",
        "name": "DummyRegressor",
        "family": "Referencia",
        "scope": "obligatorio",
        "image": "/static/images/modelos/dummy_regressor_funcionamiento.png",
        "formula": "ŷ = media(y_train)  o  mediana(y_train)",
        "summary": "Predice una constante (media o mediana del entrenamiento) sin usar features. Sirve como línea base mínima.",
        "scaling_note": "No usa predictores; establece el umbral mínimo que todo modelo útil debe superar.",
        "parameters": [
            {
                "name": "strategy",
                "label": "Estrategia",
                "type": "select",
                "default": "mean",
                "options": ["mean", "median"],
                "help": "Media o mediana del objetivo en entrenamiento.",
            }
        ],
    },
    {
        "id": "linear",
        "name": "LinearRegression",
        "family": "Lineales",
        "scope": "obligatorio",
        "image": "/static/images/modelos/Linear_regression_funcionamiento.png",
        "formula": "ŷ = b + Σ β_j · x_j",
        "summary": "Ajuste lineal por mínimos cuadrados ordinarios sobre las variables preparadas.",
        "scaling_note": "Sensible a colinealidad; los coeficientes dependen de la escala si no se estandariza.",
        "parameters": [],
    },
    {
        "id": "ridge",
        "name": "Ridge",
        "family": "Lineales",
        "scope": "obligatorio",
        "image": "/static/images/modelos/elastic_net_funcionamiento.png",
        "formula": "min Σ(y_i − ŷ_i)² + α ||β||₂²",
        "summary": "Regresión lineal con penalización L2 que contrae coeficientes de forma gradual ante colinealidad.",
        "scaling_note": "Requiere estandarización previa en el pipeline para penalizar por igual.",
        "parameters": [
            {
                "name": "alpha",
                "label": "Penalización (alpha)",
                "type": "number",
                "default": 1.0,
                "min": 0.001,
                "max": 1000000.0,
                "step": "any",
                "help": "Mayor alpha refuerza la contracción L2 (> 0).",
            }
        ],
    },
    {
        "id": "lasso",
        "name": "Lasso",
        "family": "Lineales",
        "scope": "obligatorio",
        "image": "/static/images/modelos/lasso_funcionamiento.png",
        "formula": "min (1/2n)Σ(y_i − ŷ_i)² + α ||β||₁",
        "summary": "Regresión lineal con penalización L1 capaz de anular coeficientes poco informativos.",
        "scaling_note": "Requiere escalado; con colinealidad puede seleccionar una variable y anular otra sin causalidad.",
        "parameters": [
            {
                "name": "alpha",
                "label": "Penalización (alpha)",
                "type": "number",
                "default": 1000.0,
                "min": 0.001,
                "max": 1000000.0,
                "step": "any",
                "help": "Controla la intensidad de la penalización L1.",
            },
            {
                "name": "max_iter",
                "label": "Iteraciones máximas",
                "type": "integer",
                "default": 5000,
                "min": 100,
                "max": 20000,
                "step": 100,
                "help": "Tope de iteraciones del optimizador coordenado.",
            },
        ],
    },
    {
        "id": "elasticnet",
        "name": "ElasticNet",
        "family": "Lineales",
        "scope": "obligatorio",
        "image": "/static/images/modelos/elastic_net_funcionamiento.png",
        "formula": "L1 (ρ) + L2 (1−ρ) combinadas",
        "summary": "Combina penalización L1 y L2 mediante alpha y l1_ratio.",
        "scaling_note": "Requiere escalado; equilibrio entre selección L1 y contracción L2.",
        "parameters": [
            {
                "name": "alpha",
                "label": "Penalización (alpha)",
                "type": "number",
                "default": 1000.0,
                "min": 0.001,
                "max": 1000000.0,
                "step": "any",
                "help": "Magnitud global de la regularización.",
            },
            {
                "name": "l1_ratio",
                "label": "Proporción L1 (l1_ratio)",
                "type": "number",
                "default": 0.5,
                "min": 0.05,
                "max": 0.95,
                "step": 0.05,
                "help": "Proporción entre L1 y L2, estrictamente entre 0 y 1.",
            },
            {
                "name": "max_iter",
                "label": "Iteraciones máximas",
                "type": "integer",
                "default": 5000,
                "min": 100,
                "max": 20000,
                "step": 100,
                "help": "Tope de iteraciones para convergencia.",
            },
        ],
    },
    {
        "id": "decision_tree",
        "name": "DecisionTreeRegressor",
        "family": "Árboles",
        "scope": "obligatorio",
        "image": "/static/images/modelos/arbol_decision_funcionamiento.png",
        "formula": "Particiones por reglas → media en cada hoja",
        "summary": "Particiona el espacio mediante reglas secuenciales y predice la media en cada hoja.",
        "scaling_note": "No extrapola tendencias lineales fuera del rango observado.",
        "parameters": [
            {
                "name": "max_depth",
                "label": "Profundidad máxima",
                "type": "integer",
                "default": 8,
                "min": 1,
                "max": 30,
                "step": 1,
                "help": "Limita niveles del árbol para evitar sobreajuste.",
            },
            {
                "name": "min_samples_leaf",
                "label": "Mínimo por hoja",
                "type": "integer",
                "default": 5,
                "min": 1,
                "max": 100,
                "step": 1,
                "help": "Muestras mínimas exigidas en cada hoja.",
            },
        ],
    },
    {
        "id": "random_forest",
        "name": "RandomForestRegressor",
        "family": "Árboles",
        "scope": "obligatorio",
        "image": "/static/images/modelos/random_forest_funcionamiento.png",
        "formula": "ŷ = (1/T) Σ árbol_t(x)",
        "summary": "Conjunto bagging que promedia múltiples árboles aleatorizados para reducir varianza.",
        "scaling_note": "Acotado a 300 árboles y n_jobs=1 para proteger CPU compartida.",
        "parameters": [
            {
                "name": "n_estimators",
                "label": "Número de árboles",
                "type": "integer",
                "default": 200,
                "min": 10,
                "max": 300,
                "step": 10,
                "help": "Cantidad de árboles promediados (10 a 300).",
            },
            {
                "name": "max_depth",
                "label": "Profundidad máxima",
                "type": "integer",
                "default": 12,
                "min": 1,
                "max": 30,
                "step": 1,
                "help": "Profundidad máxima por árbol.",
            },
            {
                "name": "min_samples_leaf",
                "label": "Mínimo por hoja",
                "type": "integer",
                "default": 3,
                "min": 1,
                "max": 100,
                "step": 1,
                "help": "Soporte mínimo en hojas.",
            },
        ],
    },
    {
        "id": "gradient_boosting",
        "name": "GradientBoostingRegressor",
        "family": "Árboles",
        "scope": "obligatorio",
        "image": "/static/images/modelos/gradient_boosting_funcionamiento.png",
        "formula": "F_m(x) = F_{m−1}(x) + η · h_m(x)",
        "summary": "Boosting secuencial de árboles poco profundos que corrige errores paso a paso.",
        "scaling_note": "learning_rate y n_estimators deben equilibrarse conjuntamente.",
        "parameters": [
            {
                "name": "n_estimators",
                "label": "Etapas (n_estimators)",
                "type": "integer",
                "default": 200,
                "min": 10,
                "max": 300,
                "step": 10,
                "help": "Número de etapas secuenciales.",
            },
            {
                "name": "learning_rate",
                "label": "Tasa de aprendizaje",
                "type": "number",
                "default": 0.05,
                "min": 0.005,
                "max": 1.0,
                "step": 0.01,
                "help": "Contribución de cada árbol nuevo.",
            },
            {
                "name": "max_depth",
                "label": "Profundidad máxima",
                "type": "integer",
                "default": 3,
                "min": 1,
                "max": 15,
                "step": 1,
                "help": "Profundidad de cada árbol base.",
            },
        ],
    },
    {
        "id": "knn",
        "name": "KNeighborsRegressor",
        "family": "Sensibles al escalado",
        "scope": "obligatorio",
        "image": "/static/images/modelos/Kneighbors_Regressor_funcionamiento.png",
        "formula": "ŷ = Σ w_i y_i / Σ w_i  (K vecinos más cercanos)",
        "summary": "Promedia los valores objetivo de los K vecinos más cercanos en el espacio preparado.",
        "scaling_note": "Muy sensible al escalado de features; K se valida frente al tamaño de cada fold.",
        "parameters": [
            {
                "name": "n_neighbors",
                "label": "Vecinos (K)",
                "type": "integer",
                "default": 5,
                "min": 1,
                "max": 200,
                "step": 1,
                "help": "Debe ser menor o igual al tamaño de entrenamiento por fold.",
            },
            {
                "name": "weights",
                "label": "Ponderación",
                "type": "select",
                "default": "distance",
                "options": ["uniform", "distance"],
                "help": "uniform promedia igual; distance pondera por inverso de distancia.",
            },
            {
                "name": "metric",
                "label": "Métrica de distancia",
                "type": "select",
                "default": "minkowski",
                "options": ["minkowski", "euclidean", "manhattan"],
                "help": "Distancia utilizada para buscar vecinos.",
            },
            {
                "name": "p",
                "label": "Exponente p (Minkowski)",
                "type": "integer",
                "default": 2,
                "min": 1,
                "max": 2,
                "step": 1,
                "visible_when": {"field": "metric", "in": ["minkowski"]},
                "help": "1 = Manhattan, 2 = Euclídea (solo aplica con metric=minkowski).",
            },
        ],
    },
    {
        "id": "svr",
        "name": "SVR",
        "family": "Sensibles al escalado",
        "scope": "obligatorio",
        "image": "/static/images/modelos/svr_funcionamiento.png",
        "formula": "Pérdida ε-insensible: max(0, |y − ŷ| − ε) + kernel",
        "summary": "Regresión de vectores soporte con banda de tolerancia epsilon y regularización C.",
        "scaling_note": "Escala predictores y objetivo en pipeline; las métricas vuelven siempre a EUR.",
        "parameters": [
            {
                "name": "kernel",
                "label": "Kernel",
                "type": "select",
                "default": "rbf",
                "options": ["rbf", "linear", "poly"],
                "help": "RBF permite no linealidad; linear no usa gamma.",
            },
            {
                "name": "C",
                "label": "Regularización (C)",
                "type": "number",
                "default": 100.0,
                "min": 0.01,
                "max": 10000.0,
                "step": "any",
                "help": "Equilibrio entre margen plano y errores fuera de epsilon.",
            },
            {
                "name": "epsilon",
                "label": "Banda epsilon",
                "type": "number",
                "default": 0.1,
                "min": 0.0,
                "max": 1000.0,
                "step": 0.05,
                "help": "Tolerancia en escala estándar del objetivo.",
            },
            {
                "name": "gamma",
                "label": "Gamma",
                "type": "select",
                "default": "scale",
                "options": ["scale", "auto"],
                "visible_when": {"field": "kernel", "in": ["rbf", "poly"]},
                "help": "Escala espacial del kernel (solo rbf o poly).",
            },
        ],
    },
    {
        "id": "mlp",
        "name": "MLPRegressor",
        "family": "Sensibles al escalado",
        "scope": "obligatorio",
        "image": "/static/images/modelos/MLP_Regressor.png",
        "formula": "ŷ = W_out · σ(W_2 · σ(W_1 x + b_1) + b_2) + b_out",
        "summary": "Perceptrón multicapa con activaciones no lineales, parada temprana y salida lineal.",
        "scaling_note": "Escala X e y dentro del pipeline para optimizar de forma estable.",
        "parameters": [
            {
                "name": "activation",
                "label": "Activación",
                "type": "select",
                "default": "relu",
                "options": ["relu", "tanh", "logistic"],
                "help": "Función no lineal de las capas ocultas.",
            },
            {
                "name": "solver",
                "label": "Optimizador",
                "type": "select",
                "default": "adam",
                "options": ["adam", "lbfgs", "sgd"],
                "help": "Algoritmo de optimización de pesos.",
            },
            {
                "name": "alpha",
                "label": "Regularización L2 (alpha)",
                "type": "number",
                "default": 0.0001,
                "min": 0.000001,
                "max": 10.0,
                "step": "any",
                "help": "Penalización L2 sobre los pesos de la red.",
            },
            {
                "name": "learning_rate_init",
                "label": "Tasa de aprendizaje inicial",
                "type": "number",
                "default": 0.001,
                "min": 0.00001,
                "max": 1.0,
                "step": "any",
                "visible_when": {"field": "solver", "in": ["adam", "sgd"]},
                "help": "Solo aplica para optimizadores adam y sgd.",
            },
            {
                "name": "max_iter",
                "label": "Iteraciones máximas",
                "type": "integer",
                "default": 500,
                "min": 50,
                "max": 1000,
                "step": 50,
                "help": "Límite de épocas para controlar tiempo de entrenamiento.",
            },
            {
                "name": "early_stopping",
                "label": "Parada temprana",
                "type": "boolean",
                "default": True,
                "help": "Detiene si no mejora la validación interna.",
            },
        ],
    },
    # --- Ampliaciones registradas (no lineales, logarítmicas y robustas) ---
    {
        "id": "polynomial_ridge",
        "name": "Polynomial + Ridge",
        "family": "Polinómicos / Log / Robustos",
        "scope": "ampliacion",
        "image": None,
        "formula": "ŷ = b + Σ β_j x_j + Σ γ_{jk} x_j x_k  (con PolynomialFeatures + Ridge L2)",
        "summary": "Expande variables numéricas a términos cuadráticos/cúbicos e interacciones dentro del Pipeline, manteniendo linealidad en parámetros y regularización L2.",
        "scaling_note": "PolynomialFeatures se ajusta solo en cada fold de entrenamiento; el escalado posterior evita explosión de coeficientes.",
        "parameters": [
            {
                "name": "degree",
                "label": "Grado polinómico",
                "type": "integer",
                "default": 2,
                "min": 2,
                "max": 4,
                "step": 1,
                "help": "Grado 2 captura curvatura e interacciones cuadráticas sin explotar dimensión.",
            },
            {
                "name": "alpha",
                "label": "Penalización L2 (alpha)",
                "type": "number",
                "default": 10.0,
                "min": 0.001,
                "max": 1000000.0,
                "step": "any",
                "help": "Regulariza términos de orden superior para controlar varianza.",
            },
        ],
    },
    {
        "id": "log_target_ridge",
        "name": "Log-Target Ridge (log1p)",
        "family": "Polinómicos / Log / Robustos",
        "scope": "ampliacion",
        "image": None,
        "formula": "log(1 + ŷ) = b + Σ β_j x_j   ⇒   ŷ = exp(Xβ) − 1",
        "summary": "Modela el logaritmo del precio (transformación log1p/expm1 en TransformedTargetRegressor), convirtiendo efectos aditivos en multiplicativos y evitando predicciones negativas.",
        "scaling_note": "Útil cuando el objetivo positivo tiene cola derecha asimétrica; las métricas MAE/RMSE siguen reportándose en EUR reales.",
        "parameters": [
            {
                "name": "alpha",
                "label": "Penalización L2 (alpha)",
                "type": "number",
                "default": 1.0,
                "min": 0.001,
                "max": 1000000.0,
                "step": "any",
                "help": "Contracción Ridge en el espacio logarítmico.",
            }
        ],
    },
    {
        "id": "spline_ridge",
        "name": "SplineTransformer + Ridge",
        "family": "Polinómicos / Log / Robustos",
        "scope": "ampliacion",
        "image": None,
        "formula": "ŷ = b + Σ_k β_k B_k(x)  (B-splines suaves por tramos)",
        "summary": "Ajusta curvas suaves por tramos (B-splines) sobre variables numéricas, capturando curvatura local sin las oscilaciones extremas en los bordes de polinomios altos.",
        "scaling_note": "Alternativa estable a PolynomialFeatures cuando hay relaciones no lineales suaves.",
        "parameters": [
            {
                "name": "n_knots",
                "label": "Nodos (n_knots)",
                "type": "integer",
                "default": 5,
                "min": 3,
                "max": 12,
                "step": 1,
                "help": "Cantidad de puntos de corte internos del spline.",
            },
            {
                "name": "degree",
                "label": "Grado del spline",
                "type": "integer",
                "default": 3,
                "min": 2,
                "max": 4,
                "step": 1,
                "help": "Grado 3 corresponde a splines cúbicos suaves.",
            },
            {
                "name": "alpha",
                "label": "Penalización L2 (alpha)",
                "type": "number",
                "default": 1.0,
                "min": 0.001,
                "max": 1000000.0,
                "step": "any",
                "help": "Suaviza las ponderaciones de las bases B-spline.",
            },
        ],
    },
    {
        "id": "huber",
        "name": "HuberRegressor",
        "family": "Polinómicos / Log / Robustos",
        "scope": "ampliacion",
        "image": None,
        "formula": "L_δ(r) = ½r² si |r| ≤ δ,  δ(|r| − ½δ) si |r| > δ",
        "summary": "Regresión lineal robusta que penaliza cuadráticamente errores pequeños y linealmente errores extremos (outliers).",
        "scaling_note": "Reduce la sensibilidad frente a viviendas atípicas sin descartar datos.",
        "parameters": [
            {
                "name": "epsilon",
                "label": "Umbral robusto (epsilon)",
                "type": "number",
                "default": 1.35,
                "min": 1.05,
                "max": 10.0,
                "step": 0.05,
                "help": "Menor epsilon da mayor resistencia a outliers (> 1.0).",
            },
            {
                "name": "alpha",
                "label": "Penalización L2 (alpha)",
                "type": "number",
                "default": 0.0001,
                "min": 0.000001,
                "max": 100.0,
                "step": "any",
                "help": "Regularización L2 sobre coeficientes.",
            },
        ],
    },
    {
        "id": "hist_gradient_boosting",
        "name": "HistGradientBoostingRegressor",
        "family": "Árboles",
        "scope": "ampliacion",
        "image": None,
        "formula": "Boosting por histogramas (estilo LightGBM nativo en scikit-learn)",
        "summary": "Gradient boosting acelerado mediante discretización en histogramas; más rápido y escalable que GradientBoosting clásico en tablas grandes.",
        "scaling_note": "Soporta relaciones no lineales e interacciones complejas con bajo coste de CPU.",
        "parameters": [
            {
                "name": "max_iter",
                "label": "Iteraciones (árboles)",
                "type": "integer",
                "default": 200,
                "min": 50,
                "max": 500,
                "step": 25,
                "help": "Número máximo de etapas boosting.",
            },
            {
                "name": "learning_rate",
                "label": "Tasa de aprendizaje",
                "type": "number",
                "default": 0.05,
                "min": 0.005,
                "max": 1.0,
                "step": 0.01,
                "help": "Contribución de cada árbol.",
            },
            {
                "name": "max_depth",
                "label": "Profundidad máxima",
                "type": "integer",
                "default": 6,
                "min": 2,
                "max": 20,
                "step": 1,
                "help": "Profundidad máxima por árbol.",
            },
        ],
    },
]

CORE_ALGORITHMS = frozenset(item["id"] for item in ALGORITHM_CATALOG if item["scope"] == "obligatorio")
EXTENSION_ALGORITHMS = frozenset(item["id"] for item in ALGORITHM_CATALOG if item["scope"] == "ampliacion")
SUPPORTED_ALGORITHMS = CORE_ALGORITHMS | EXTENSION_ALGORITHMS


def get_algorithm_meta(algorithm: str) -> dict[str, Any] | None:
    for item in ALGORITHM_CATALOG:
        if item["id"] == algorithm:
            return item
    return None


def validate_algorithm_request(
    algorithm: str,
    parameters: dict[str, Any] | None = None,
    min_fold_train_size: int | None = None,
) -> dict[str, Any]:
    params = dict(parameters or {})
    if algorithm in ESTIMATOR_REGISTRY:
        return validate_parameters(ESTIMATOR_REGISTRY[algorithm], params)
    if algorithm in TREE_REGISTRY:
        return validate_tree_parameters(TREE_REGISTRY[algorithm], params)
    if algorithm in SENSITIVE_REGISTRY:
        merged = validate_sensitive_parameters(SENSITIVE_REGISTRY[algorithm], params)
        if algorithm == "knn" and min_fold_train_size is not None:
            if merged["n_neighbors"] > min_fold_train_size:
                raise ValueError(
                    f"n_neighbors ({merged['n_neighbors']}) supera el tamano minimo de fold ({min_fold_train_size})."
                )
        return merged
    if algorithm in EXTENSION_REGISTRY:
        return validate_extension_parameters(EXTENSION_REGISTRY[algorithm], params)
    raise ValueError(f"Algoritmo no permitido: {algorithm}.")


def create_registered_estimator(
    algorithm: str,
    parameters: dict[str, Any] | None = None,
    min_fold_train_size: int | None = None,
):
    validated = validate_algorithm_request(
        algorithm,
        parameters,
        min_fold_train_size=min_fold_train_size,
    )
    if algorithm in ESTIMATOR_REGISTRY:
        estimator = create_estimator(ESTIMATOR_REGISTRY[algorithm], parameters)
    elif algorithm in TREE_REGISTRY:
        estimator = create_tree_estimator(TREE_REGISTRY[algorithm], parameters)
    elif algorithm in SENSITIVE_REGISTRY:
        estimator = create_sensitive_estimator(SENSITIVE_REGISTRY[algorithm], parameters)
    else:
        raise ValueError(f"Algoritmo no permitido: {algorithm}.")

    if algorithm in TARGET_SCALED_ALGORITHMS:
        estimator = TransformedTargetRegressor(
            regressor=estimator,
            transformer=StandardScaler(),
        )
    return estimator, validated


def build_model_pipeline(
    algorithm: str,
    parameters: dict[str, Any] | None,
    numeric_columns: list[str],
    categorical_columns: list[str],
    min_fold_train_size: int | None = None,
) -> tuple[Pipeline, dict[str, Any]]:
    if algorithm in EXTENSION_REGISTRY:
        return create_extension_pipeline(
            algorithm=algorithm,
            parameters=parameters,
            numeric_columns=numeric_columns,
            categorical_columns=categorical_columns,
        )

    estimator, validated = create_registered_estimator(
        algorithm,
        parameters,
        min_fold_train_size=min_fold_train_size,
    )
    preprocessor = build_preprocessing_pipeline(numeric_columns, categorical_columns)
    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor.named_steps["preprocessor"]),
            ("estimator", estimator),
        ]
    )
    return pipeline, validated
