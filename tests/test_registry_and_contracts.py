import pytest
from fastapi import HTTPException

from app.ml.registry import (
    ALGORITHM_CATALOG,
    CORE_ALGORITHMS,
    EXTENSION_ALGORITHMS,
    SUPPORTED_ALGORITHMS,
    build_model_pipeline,
    validate_algorithm_request,
)
from app.security.principal import AuthenticatedPrincipal
import app.main as main_module
from fastapi.testclient import TestClient


client = TestClient(main_module.app)


def test_registry_contains_eleven_core_and_five_extension_algorithms() -> None:
    expected = {
        "dummy",
        "linear",
        "ridge",
        "lasso",
        "elasticnet",
        "decision_tree",
        "random_forest",
        "gradient_boosting",
        "knn",
        "svr",
        "mlp",
    }
    assert CORE_ALGORITHMS == expected
    assert len(CORE_ALGORITHMS) == 11
    assert len(EXTENSION_ALGORITHMS) == 5
    assert SUPPORTED_ALGORITHMS == CORE_ALGORITHMS | EXTENSION_ALGORITHMS
    assert len(ALGORITHM_CATALOG) == 16


def test_conditional_parameter_validation_rules() -> None:
    with pytest.raises(ValueError, match="gamma"):
        validate_algorithm_request("svr", {"kernel": "linear", "gamma": "auto"})

    with pytest.raises(ValueError, match="p solo aplica"):
        validate_algorithm_request("knn", {"metric": "euclidean", "p": 1})

    with pytest.raises(ValueError, match="n_neighbors"):
        validate_algorithm_request("knn", {"n_neighbors": 25}, min_fold_train_size=20)

    with pytest.raises(ValueError, match="learning_rate_init"):
        validate_algorithm_request("mlp", {"solver": "lbfgs", "learning_rate_init": 0.01})

    with pytest.raises(ValueError, match="hidden_layer_sizes"):
        validate_algorithm_request("mlp", {"hidden_layer_sizes": [128, 128, 128, 128]})


def test_build_model_pipeline_for_all_registered_algorithms() -> None:
    import pandas as pd

    df = pd.DataFrame(
        {
            "superficie": [50.0 + i * 3 for i in range(30)],
            "edad": [i % 20 for i in range(30)],
            "zona": ["centro" if i % 2 == 0 else "norte" for i in range(30)],
            "habitaciones": [1 + (i % 4) for i in range(30)],
        }
    )
    target = pd.Series([100000.0 + i * 2500 for i in range(30)])
    for algo in SUPPORTED_ALGORITHMS:
        pipeline, _ = build_model_pipeline(
            algorithm=algo,
            parameters={},
            numeric_columns=["superficie", "edad", "habitaciones"],
            categorical_columns=["zona"],
            min_fold_train_size=24,
        )
        pipeline.fit(df, target)
        preds = pipeline.predict(df.iloc[:2])
        assert len(preds) == 2


def test_algorithms_endpoint_returns_core_and_extension_specs() -> None:
    response = client.get("/api/algorithms")
    assert response.status_code == 200
    algos = response.json()["algorithms"]
    assert len(algos) == 16


def test_private_endpoints_reject_unauthenticated_requests(monkeypatch) -> None:
    monkeypatch.setenv("APP_AUTH_MODE", "oidc")
    for method, path in (
        ("GET", "/api/datasets"),
        ("GET", "/api/jobs"),
        ("GET", "/api/models"),
        ("POST", "/api/experiments"),
    ):
        response = client.request(method, path)
        assert response.status_code == 401


def test_lector_cannot_submit_experiment_but_can_list_models(monkeypatch) -> None:
    lector = AuthenticatedPrincipal(sub="user-lector", roles=frozenset({"lector"}), mfa=True)
    monkeypatch.setattr("app.dependencies.get_authenticated_principal", lambda req: lector)
    monkeypatch.setattr("app.security.principal.get_authenticated_principal", lambda req: lector)
    monkeypatch.setattr("app.routes.predictions.list_registered_models", lambda owner_sub: [])

    models_resp = client.get("/api/models")
    assert models_resp.status_code == 200
    assert models_resp.json() == {"models": []}

    exp_resp = client.post(
        "/api/experiments",
        headers={"Authorization": "Bearer fake-handled-by-monkeypatch", "Idempotency-Key": "k1"},
        json={"dataset_id": "11111111-1111-1111-1111-111111111111", "algorithm": "ridge"},
    )
    assert exp_resp.status_code == 403


def test_admin_without_analista_cannot_read_private_datasets(monkeypatch) -> None:
    admin = AuthenticatedPrincipal(sub="user-admin", roles=frozenset({"administrador"}), mfa=True)
    monkeypatch.setattr("app.dependencies.get_authenticated_principal", lambda req: admin)
    monkeypatch.setattr("app.security.principal.get_authenticated_principal", lambda req: admin)

    resp = client.get("/api/datasets")
    assert resp.status_code == 403


def test_owner_isolation_returns_404_for_other_user_dataset_and_model(monkeypatch) -> None:
    bruno = AuthenticatedPrincipal(sub="bruno-sub", roles=frozenset({"analista"}), mfa=True)
    monkeypatch.setattr("app.dependencies.get_authenticated_principal", lambda req: bruno)
    monkeypatch.setattr("app.security.principal.get_authenticated_principal", lambda req: bruno)
    monkeypatch.setattr("app.routes.datasets.get_dataset", lambda owner_sub, dataset_id: None)
    monkeypatch.setattr("app.routes.predictions.get_registered_model", lambda owner_sub, model_id: None)

    ds_resp = client.get("/api/datasets/11111111-1111-1111-1111-111111111111")
    assert ds_resp.status_code == 404

    pred_resp = client.post(
        "/api/models/22222222-2222-2222-2222-222222222222/predict",
        headers={"Authorization": "Bearer fake-handled-by-monkeypatch"},
        json={"rows": [{"row_id": "A", "features": {"superficie": 80.0}}]},
    )
    assert pred_resp.status_code == 404


def test_experiment_rejects_invalid_algorithm_or_params(monkeypatch) -> None:
    ana = AuthenticatedPrincipal(sub="ana-sub", roles=frozenset({"analista"}), mfa=True)
    monkeypatch.setattr("app.dependencies.get_authenticated_principal", lambda req: ana)
    monkeypatch.setattr("app.security.principal.get_authenticated_principal", lambda req: ana)
    monkeypatch.setattr(
        "app.routes.jobs.get_dataset",
        lambda owner_sub, dataset_id: {"id": dataset_id, "row_count": 2000},
    )

    bad_algo = client.post(
        "/api/experiments",
        headers={"Authorization": "Bearer token", "Idempotency-Key": "k-bad-algo"},
        json={"dataset_id": "11111111-1111-1111-1111-111111111111", "algorithm": "catboost"},
    )
    assert bad_algo.status_code == 422

    bad_params = client.post(
        "/api/experiments",
        headers={"Authorization": "Bearer token", "Idempotency-Key": "k-bad-params"},
        json={
            "dataset_id": "11111111-1111-1111-1111-111111111111",
            "algorithm": "svr",
            "parameters": {"kernel": "linear", "gamma": "auto"},
        },
    )
    assert bad_params.status_code == 422
