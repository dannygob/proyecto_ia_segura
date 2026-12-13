import time
from typing import Any

import httpx
import jwt
from jwt import PyJWKClient


class JwtValidationError(ValueError):
    pass


class JWKSVerifier:
    def __init__(
        self,
        jwks_url: str,
        issuer: str,
        audience: str,
        cache_ttl_seconds: int = 300,
    ) -> None:
        self.jwks_url = jwks_url
        self.issuer = issuer
        self.audience = audience
        self.cache_ttl_seconds = cache_ttl_seconds
        self._client = PyJWKClient(
            jwks_url,
            cache_keys=True,
            lifespan=cache_ttl_seconds,
        )

    def verify(self, token: str, audience: str | None = None) -> dict[str, Any]:
        try:
            signing_key = self._client.get_signing_key_from_jwt(token)
            return jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                issuer=self.issuer,
                audience=audience or self.audience,
                options={
                    "require": ["sub", "iss", "aud", "exp"],
                    "verify_aud": True,
                    "verify_iss": True,
                    "verify_exp": True,
                    "verify_nbf": True,
                },
            )
        except jwt.PyJWTError as exc:
            raise JwtValidationError("Access token invalido.") from exc


def verify_token_with_jwks(
    token: str,
    jwks: dict,
    issuer: str,
    audience: str,
) -> dict[str, Any]:
    try:
        unverified = jwt.decode(token, options={"verify_signature": False})
    except jwt.PyJWTError as exc:
        raise JwtValidationError("Token mal formado.") from exc
    kid = unverified.get("kid")
    if kid is None:
        kid = jwt.get_unverified_header(token).get("kid")
    matching = [
        key
        for key in jwks.get("keys", [])
        if kid is None or key.get("kid") == kid
    ]
    if not matching:
        raise JwtValidationError("Clave no disponible.")
    try:
        public_key = jwt.algorithms.RSAAlgorithm.from_jwk(matching[0])
        return jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            issuer=issuer,
            audience=audience,
            options={
                "require": ["sub", "iss", "aud", "exp"],
                "verify_aud": True,
                "verify_iss": True,
                "verify_exp": True,
                "verify_nbf": True,
            },
        )
    except jwt.PyJWTError as exc:
        raise JwtValidationError("Access token invalido.") from exc
