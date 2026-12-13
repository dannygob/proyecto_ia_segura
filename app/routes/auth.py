import base64
import hashlib
import os
import secrets
import json
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from redis import Redis

from app.config import get_redis_url
from app.security.jwt_validation import JWKSVerifier, JwtValidationError
from app.security.principal import get_authenticated_principal


router = APIRouter(prefix="/auth", tags=["auth"])


def redis_session_client() -> Redis:
    return Redis.from_url(get_redis_url())


def is_secure_cookie(request: Request) -> bool:
    configured = os.getenv("SESSION_COOKIE_SECURE")
    if configured is not None:
        return configured.lower() == "true"
    forwarded_proto = request.headers.get("x-forwarded-proto", "").lower()
    return forwarded_proto == "https" or request.url.scheme == "https"


@router.get("/csrf")
def csrf(request: Request):
    token = secrets.token_urlsafe(32)
    response = JSONResponse(
        content={"csrf_token": token},
        status_code=200,
    )
    response.set_cookie(
        "csrf_token",
        token,
        httponly=True,
        secure=is_secure_cookie(request),
        samesite="strict",
        max_age=3600,
    )
    return response


def pkce_pair() -> tuple[str, str]:
    verifier = base64.urlsafe_b64encode(os.urandom(64)).decode("ascii").rstrip("=")
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode("ascii")).digest()
    ).decode("ascii").rstrip("=")
    return verifier, challenge


@router.get("/login")
def login(request: Request) -> RedirectResponse:
    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    verifier, challenge = pkce_pair()
    redis = redis_session_client()
    redis.setex(
        f"oidc-state:{state}",
        600,
        f"{nonce}|{verifier}",
    )
    authorization_endpoint = os.getenv(
        "OIDC_AUTHORIZATION_ENDPOINT",
        "https://127.0.0.1:18443/realms/ia-safe/protocol/openid-connect/auth",
    )
    authorization_url = authorization_endpoint + "?" + urlencode(
        {
            "response_type": "code",
            "client_id": os.getenv("OIDC_CLIENT_ID", "ia-web"),
            "redirect_uri": os.getenv(
                "OIDC_REDIRECT_URI",
                "https://127.0.0.1:18443/auth/callback",
            ),
            "scope": "openid profile",
            "state": state,
            "nonce": nonce,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
    )
    return RedirectResponse(url=authorization_url)


@router.get("/callback")
def callback(
    request: Request,
    code: str,
    state: str,
) -> RedirectResponse:
    redis = redis_session_client()
    stored = redis.get(f"oidc-state:{state}")
    if stored is None:
        raise HTTPException(status_code=400, detail="State OIDC invalido.")
    redis.delete(f"oidc-state:{state}")
    nonce, verifier = stored.decode("utf-8").split("|", 1)
    token_endpoint = os.getenv(
        "OIDC_TOKEN_ENDPOINT",
        "http://keycloak:8080/realms/ia-safe/protocol/openid-connect/token",
    )
    with httpx.Client(timeout=5.0) as client:
        token_response = client.post(
            token_endpoint,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": os.getenv(
                    "OIDC_REDIRECT_URI",
                    "https://127.0.0.1:18443/auth/callback",
                ),
                "client_id": os.getenv("OIDC_CLIENT_ID", "ia-web"),
                "client_secret": os.getenv("OIDC_CLIENT_SECRET", ""),
                "code_verifier": verifier,
            },
        )
    if token_response.status_code != 200:
        raise HTTPException(status_code=401, detail="Intercambio OIDC fallido.")
    tokens = token_response.json()
    access_token = tokens.get("access_token")
    id_token = tokens.get("id_token")
    if not access_token or not id_token:
        raise HTTPException(status_code=401, detail="Tokens OIDC incompletos.")

    verifier_jwt = JWKSVerifier(
        os.getenv(
            "OIDC_JWKS_URL",
            "http://keycloak:8080/realms/ia-safe/protocol/openid-connect/certs",
        ),
        os.getenv(
            "OIDC_ISSUER",
            "https://127.0.0.1:18443/realms/ia-safe",
        ),
        os.getenv("OIDC_API_AUDIENCE", "ia-api"),
    )
    try:
        claims = verifier_jwt.verify(access_token)
    except JwtValidationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    try:
        id_claims = verifier_jwt.verify(
            id_token,
            audience=os.getenv("OIDC_CLIENT_ID", "ia-web"),
        )
    except JwtValidationError as exc:
        raise HTTPException(status_code=401, detail="ID token invalido.") from exc
    if id_claims.get("nonce") != nonce:
        raise HTTPException(status_code=401, detail="Nonce OIDC invalido.")

    amr = claims.get("amr", [])
    acr = str(claims.get("acr", ""))
    mfa = "otp" in amr or acr not in {"", "0", "1"}
    if not mfa:
        raise HTTPException(status_code=401, detail="MFA obligatorio.")

    sid = secrets.token_urlsafe(32)
    redis.setex(
        f"session:{sid}",
        3600,
        json.dumps(
            {
                "access_token": access_token,
                "id_token": id_token,
                "sub": claims["sub"],
                "roles": claims.get("realm_access", {}).get("roles", []),
                "mfa": True,
            },
            ensure_ascii=False,
        ),
    )
    response = RedirectResponse(url="/ui/", status_code=303)
    response.set_cookie(
        os.getenv("SESSION_COOKIE_NAME", "ia_session"),
        sid,
        httponly=True,
        secure=is_secure_cookie(request),
        samesite="lax",
        max_age=3600,
    )
    return response


@router.post("/logout")
def logout(request: Request) -> RedirectResponse:
    cookie_name = os.getenv("SESSION_COOKIE_NAME", "ia_session")
    sid = request.cookies.get(cookie_name)
    if sid:
        redis_session_client().delete(f"session:{sid}")
    response = RedirectResponse(url="/ui/", status_code=303)
    response.delete_cookie(cookie_name)
    response.delete_cookie("csrf_token")
    return response


@router.get("/me")
def me(
    request: Request,
    authorization: str | None = Header(default=None),
) -> dict:
    principal = get_authenticated_principal(request)
    return {
        "sub": principal.sub,
        "authenticated": True,
        "mfa": principal.mfa,
        "roles": sorted(principal.roles),
    }
