from fastapi.testclient import TestClient

import app.main as main_module


client = TestClient(main_module.app)


def test_liveness_does_not_require_dependencies() -> None:
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_readiness_succeeds_when_dependencies_are_ready(
    monkeypatch,
) -> None:
    monkeypatch.setattr(main_module, "check_postgres", lambda: True)
    monkeypatch.setattr(main_module, "check_redis", lambda: True)

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "dependencies": {
            "postgresql": True,
            "redis": True,
        },
    }


def test_readiness_fails_when_dependency_is_unavailable(
    monkeypatch,
) -> None:
    monkeypatch.setattr(main_module, "check_postgres", lambda: False)
    monkeypatch.setattr(main_module, "check_redis", lambda: True)

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "degraded"
    assert response.json()["dependencies"]["postgresql"] is False

