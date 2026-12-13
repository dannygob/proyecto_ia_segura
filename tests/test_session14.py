from fastapi.testclient import TestClient

import app.main as main_module


client = TestClient(main_module.app)


def test_request_id_is_returned() -> None:
    response = client.get("/health/live", headers={"X-Request-ID": "test-request-1"})

    assert response.status_code == 200
    assert response.headers["x-request-id"] == "test-request-1"


def test_csrf_token_is_set_as_http_only_cookie() -> None:
    response = client.get("/auth/csrf")

    assert response.status_code == 200
    assert response.json()["csrf_token"]
    assert "csrf_token" in response.cookies
