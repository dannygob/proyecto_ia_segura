from unittest.mock import MagicMock

from fastapi.testclient import TestClient

import app.main as main_module
from app.middleware import is_trusted_source


client = TestClient(main_module.app)


def test_health_endpoints_add_request_id() -> None:
    """Test that health endpoints include X-Request-ID header."""
    response = client.get("/health/live")
    assert response.status_code == 200
    assert "X-Request-ID" in response.headers


def test_security_headers_present(monkeypatch) -> None:
    """Test that security headers are included in responses."""
    monkeypatch.setattr(main_module, "check_postgres", lambda: True)
    monkeypatch.setattr(main_module, "check_redis", lambda: True)

    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert response.headers.get("Referrer-Policy") == "no-referrer"
    csp = response.headers.get("Content-Security-Policy", "")
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp


def test_trusted_source_detection() -> None:
    """Test that trusted source detection works correctly."""
    request = MagicMock()
    request.client = None
    assert is_trusted_source(request) is False

    request.client = MagicMock()
    request.client.host = "127.0.0.1"
    assert is_trusted_source(request) is True

    request.client.host = "172.18.0.5"
    assert is_trusted_source(request) is True

    request.client.host = "8.8.8.8"
    assert is_trusted_source(request) is False
