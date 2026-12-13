import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.i18n.catalog import (
    CATALOGS,
    get_algorithm_copy,
    get_catalog,
    get_parameter_copy,
)
from app.ml.registry import ALGORITHM_CATALOG
from app.routes.auth import is_secure_cookie


router = APIRouter(prefix="/ui", tags=["ui"])
templates = Jinja2Templates(directory="app/templates")
REPORTS_DIR = Path(__file__).resolve().parents[2] / "reports"

DEFAULT_BENCHMARKS: list[dict[str, Any]] = [
    {"id": "dummy", "name": "DummyRegressor", "family": "Referencia", "scope": "obligatorio", "mae": 52650.80, "rmse": 64061.69, "r2": -0.00034, "bias": 0.0, "pearson": -0.02468, "warnings": []},
    {"id": "linear", "name": "LinearRegression", "family": "Lineales", "scope": "obligatorio", "mae": 14602.59, "rmse": 18321.76, "r2": 0.91817, "bias": -11.57, "pearson": 0.95821, "warnings": []},
    {"id": "ridge", "name": "Ridge", "family": "Lineales", "scope": "obligatorio", "mae": 14604.37, "rmse": 18322.02, "r2": 0.91817, "bias": -11.50, "pearson": 0.95821, "warnings": []},
    {"id": "lasso", "name": "Lasso", "family": "Lineales", "scope": "obligatorio", "mae": 15146.84, "rmse": 18954.94, "r2": 0.91242, "bias": -7.04, "pearson": 0.95605, "warnings": []},
    {"id": "elasticnet", "name": "ElasticNet", "family": "Lineales", "scope": "obligatorio", "mae": 52563.26, "rmse": 63956.29, "r2": 0.00295, "bias": 0.03, "pearson": 0.23398, "warnings": []},
    {"id": "decision_tree", "name": "DecisionTreeRegressor", "family": "Árboles", "scope": "obligatorio", "mae": 21327.67, "rmse": 26644.73, "r2": 0.82695, "bias": 573.79, "pearson": 0.91025, "warnings": []},
    {"id": "random_forest", "name": "RandomForestRegressor", "family": "Árboles", "scope": "obligatorio", "mae": 17012.37, "rmse": 21144.20, "r2": 0.89102, "bias": -146.81, "pearson": 0.94421, "warnings": []},
    {"id": "gradient_boosting", "name": "GradientBoostingRegressor", "family": "Árboles", "scope": "obligatorio", "mae": 15474.03, "rmse": 19396.06, "r2": 0.90830, "bias": 29.30, "pearson": 0.95313, "warnings": []},
    {"id": "knn", "name": "KNeighborsRegressor", "family": "Sensibles al escalado", "scope": "obligatorio", "mae": 17161.28, "rmse": 21617.82, "r2": 0.88609, "bias": -82.87, "pearson": 0.94136, "warnings": []},
    {"id": "svr", "name": "SVR", "family": "Sensibles al escalado", "scope": "obligatorio", "mae": 16641.84, "rmse": 20890.93, "r2": 0.89362, "bias": -142.95, "pearson": 0.94575, "warnings": []},
    {"id": "mlp", "name": "MLPRegressor", "family": "Sensibles al escalado", "scope": "obligatorio", "mae": 15143.35, "rmse": 18846.72, "r2": 0.91342, "bias": -146.97, "pearson": 0.95574, "warnings": []},
]


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _load_benchmark_metrics() -> list[dict[str, Any]]:
    meta_map = {item["id"]: item for item in ALGORITHM_CATALOG}
    combined: list[dict[str, Any]] = []
    for filename in (
        "session5_comparison.json",
        "session6_comparison.json",
        "session7_comparison.json",
        "extensions_comparison.json",
    ):
        data = _read_json(REPORTS_DIR / filename)
        if isinstance(data, dict):
            for key, entry in data.items():
                if isinstance(entry, dict) and entry.get("rmse") is not None:
                    meta = meta_map.get(key, {})
                    combined.append(
                        {
                            "id": key,
                            "name": entry.get("name", key),
                            "family": meta.get("family", "Regresión"),
                            "scope": meta.get("scope", "obligatorio"),
                            "mae": entry.get("mae"),
                            "rmse": entry.get("rmse"),
                            "r2": entry.get("r2"),
                            "bias": entry.get("bias"),
                            "pearson": entry.get("pearson"),
                            "parameters": entry.get("parameters", {}),
                            "warnings": entry.get("warnings", []),
                        }
                    )
    return combined or DEFAULT_BENCHMARKS


def _load_ui_context() -> dict[str, Any]:
    metrics = _load_benchmark_metrics()
    residuals_raw = _read_json(REPORTS_DIR / "session8_residuals.json") or {}
    residuals = {
        "convention": residuals_raw.get("convention", "residual = observed - predicted"),
        "bias_prediction_minus_observed": residuals_raw.get("bias_prediction_minus_observed"),
        "point_count": residuals_raw.get("point_count", 0),
        "histogram": residuals_raw.get("histogram", []),
        "qq_points": (residuals_raw.get("qq_points") or [])[:150],
        "points": (residuals_raw.get("points") or [])[:250],
    }
    learning_curve = _read_json(REPORTS_DIR / "session8_learning_curve.json") or {}
    final_test = _read_json(REPORTS_DIR / "session15_final_test.json") or {}
    eda = _read_json(REPORTS_DIR / "eda_session4.json") or {}
    return {
        "metrics": metrics,
        "algorithms": ALGORITHM_CATALOG,
        "residuals": residuals,
        "learning_curve": learning_curve,
        "final_test": final_test,
        "eda": eda,
    }


def locale_for_request(request: Request) -> str:
    locale = request.cookies.get("locale")
    if locale not in CATALOGS:
        locale = "es"
    return locale


@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    locale = locale_for_request(request)
    ui_data = _load_ui_context()
    algorithms = []
    for algorithm in ui_data["algorithms"]:
        localized = dict(algorithm)
        translated_copy = get_algorithm_copy(locale, algorithm["id"])
        if translated_copy:
            localized["summary"], localized["scaling_note"] = translated_copy
        localized_parameters = []
        for parameter in algorithm["parameters"]:
            localized_parameter = dict(parameter)
            translated_parameter = get_parameter_copy(locale, parameter["name"])
            if translated_parameter:
                localized_parameter["label"], localized_parameter["help"] = translated_parameter
            localized_parameters.append(localized_parameter)
        localized["parameters"] = localized_parameters
        algorithms.append(localized)
    valid_metrics = [m for m in ui_data["metrics"] if m.get("rmse") is not None]
    best_model = min(valid_metrics, key=lambda m: m["rmse"], default=None)
    dummy_model = next((m for m in valid_metrics if m["id"] == "dummy"), None)

    bootstrap_payload = {
        "metrics": ui_data["metrics"],
        "algorithms": algorithms,
        "residuals": ui_data["residuals"],
        "learning_curve": ui_data["learning_curve"],
        "final_test": ui_data["final_test"],
    }
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "t": get_catalog(locale),
            "locale": locale,
            "direction": "rtl" if locale == "ar" else "ltr",
            "metrics": ui_data["metrics"],
            "algorithms": algorithms,
            "eda": ui_data["eda"],
            "final_test": ui_data["final_test"],
            "best_model": best_model,
            "dummy_model": dummy_model,
            "bootstrap_json": json.dumps(bootstrap_payload, ensure_ascii=False),
            "ui_copy_json": json.dumps(get_catalog(locale), ensure_ascii=False),
        },
    )


@router.post("/locale")
def set_locale(request: Request, locale: str = Form(...)) -> RedirectResponse:
    safe_locale = locale if locale in CATALOGS else "es"
    response = RedirectResponse(url="/ui/", status_code=303)
    response.set_cookie(
        "locale",
        safe_locale,
        httponly=True,
        secure=is_secure_cookie(request),
        samesite="lax",
    )
    return response
