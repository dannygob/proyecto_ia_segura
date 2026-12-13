import json
import os
import secrets
from dataclasses import dataclass

import redis
from fastapi import HTTPException, Request

from app.config import get_redis_url
from app.security.jwt_validation import JWKSVerifier, JwtValidationError


ROLES = {"lector", "analista", "administrador"}


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    sub: str
    roles: frozenset[str]
    mfa: bool


def _bearer_claims(request: Request) -> dict | None:
    authorization = request.headers.get("Authorization")
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization[7:].strip()
    verifier = JWKSVerifier(
        os.getenv("OIDC_JWKS_URL", ""),
        os.getenv("OIDC_ISSUER", ""),
        os.getenv("OIDC_API_AUDIENCE", "ia-api"),
    )
    try:
        return verifier.verify(token)
    except JwtValidationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


def get_authenticated_principal(request: Request) -> AuthenticatedPrincipal:
    if os.getenv("APP_AUTH_MODE", "oidc").lower() != "oidc":
        raise HTTPException(status_code=503, detail="Modo de autenticacion no configurado.")

    claims = _bearer_claims(request)
    if claims is not None:
        sub = str(claims["sub"])
        roles = frozenset(set(claims.get("realm_access", {}).get("roles", [])) & ROLES)
        amr = claims.get("amr", [])
        acr = str(claims.get("acr", ""))
        mfa = "otp" in amr or acr not in {"", "0", "1"}
        if not mfa:
            raise HTTPException(status_code=401, detail="MFA obligatorio.")
        return AuthenticatedPrincipal(sub=sub, roles=roles, mfa=True)

    sid = request.cookies.get(os.getenv("SESSION_COOKIE_NAME", "ia_session"))
    if not sid:
        raise HTTPException(status_code=401, detail="Sesion requerida.")
    raw = redis.Redis.from_url(get_redis_url()).get(f"session:{sid}")
    if raw is None:
        raise HTTPException(status_code=401, detail="Sesion expirada.")
    try:
        session = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=401, detail="Sesion invalida.") from exc
    if not session.get("mfa"):
        raise HTTPException(status_code=401, detail="MFA obligatorio.")
    sub = str(session["sub"])
    roles = frozenset(set(session.get("roles", [])) & ROLES)
    return AuthenticatedPrincipal(sub=sub, roles=roles, mfa=True)


def require_csrf(request: Request) -> None:
    if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
        return
    authorization = request.headers.get("Authorization")
    if authorization and authorization.lower().startswith("bearer "):
        return
    cookie = request.cookies.get("csrf_token")
    header = request.headers.get("X-CSRF-Token")
    if not cookie or not header or not secrets.compare_digest(cookie, header):
        raise HTTPException(status_code=403, detail="CSRF token invalido.")
