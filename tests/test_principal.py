from fastapi import HTTPException
from starlette.requests import Request

from app.security.principal import get_authenticated_principal, require_csrf


def make_request(headers=None, cookies=None) -> Request:
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/test",
        "headers": [
            (key.lower().encode("ascii"), value.encode("ascii"))
            for key, value in (headers or {}).items()
        ],
        "query_string": b"",
        "server": ("test", 80),
        "client": ("test", 123),
        "scheme": "http",
    }
    request = Request(scope)
    if cookies:
        request.scope["headers"].append(
            (
                b"cookie",
                b"; ".join(
                    f"{key}={value}".encode("ascii")
                    for key, value in cookies.items()
                ),
            )
        )
    return request


def test_missing_session_is_rejected_in_oidc_mode(monkeypatch) -> None:
    monkeypatch.setenv("APP_AUTH_MODE", "oidc")

    try:
        get_authenticated_principal(make_request())
        raise AssertionError("Se esperaba HTTPException")
    except HTTPException as exc:
        assert exc.status_code == 401


def test_csrf_cookie_must_match_header() -> None:
    request = make_request(
        headers={"X-CSRF-Token": "token-b"},
        cookies={"csrf_token": "token-a"},
    )

    try:
        require_csrf(request)
        raise AssertionError("Se esperaba HTTPException")
    except HTTPException as exc:
        assert exc.status_code == 403


def test_csrf_matching_values_are_accepted() -> None:
    request = make_request(
        headers={"X-CSRF-Token": "token-a"},
        cookies={"csrf_token": "token-a"},
    )
    require_csrf(request)


def test_bearer_mutation_does_not_require_browser_csrf() -> None:
    request = make_request(headers={"Authorization": "Bearer test-token"})
    require_csrf(request)
