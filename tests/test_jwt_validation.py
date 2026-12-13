import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.security.jwt_validation import JwtValidationError, verify_token_with_jwks


def rsa_fixture():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    jwk = jwt.algorithms.RSAAlgorithm.to_jwk(public_key, as_dict=True)
    jwk["kid"] = "test-key-1"
    return private_key, {"keys": [jwk]}


def test_valid_rs256_token_passes() -> None:
    private_key, jwks = rsa_fixture()
    token = jwt.encode(
        {
            "sub": "user-1",
            "iss": "http://issuer.test",
            "aud": "ia-api",
            "exp": int(time.time()) + 300,
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "test-key-1"},
    )
    claims = verify_token_with_jwks(
        token,
        jwks,
        "http://issuer.test",
        "ia-api",
    )
    assert claims["sub"] == "user-1"


def test_expired_token_is_rejected() -> None:
    private_key, jwks = rsa_fixture()
    token = jwt.encode(
        {
            "sub": "user-1",
            "iss": "http://issuer.test",
            "aud": "ia-api",
            "exp": int(time.time()) - 1,
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "test-key-1"},
    )
    with pytest.raises(JwtValidationError):
        verify_token_with_jwks(
            token,
            jwks,
            "http://issuer.test",
            "ia-api",
        )


def test_wrong_audience_is_rejected() -> None:
    private_key, jwks = rsa_fixture()
    token = jwt.encode(
        {
            "sub": "user-1",
            "iss": "http://issuer.test",
            "aud": "other-api",
            "exp": int(time.time()) + 300,
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "test-key-1"},
    )
    with pytest.raises(JwtValidationError):
        verify_token_with_jwks(
            token,
            jwks,
            "http://issuer.test",
            "ia-api",
        )


def test_wrong_issuer_is_rejected() -> None:
    private_key, jwks = rsa_fixture()
    token = jwt.encode(
        {
            "sub": "user-1",
            "iss": "http://wrong.test",
            "aud": "ia-api",
            "exp": int(time.time()) + 300,
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "test-key-1"},
    )
    with pytest.raises(JwtValidationError):
        verify_token_with_jwks(
            token,
            jwks,
            "http://issuer.test",
            "ia-api",
        )


def test_non_rs256_algorithm_is_rejected() -> None:
    token = jwt.encode(
        {
            "sub": "user-1",
            "iss": "http://issuer.test",
            "aud": "ia-api",
            "exp": int(time.time()) + 300,
        },
        "test-key-that-is-at-least-32-bytes",
        algorithm="HS256",
    )
    _, jwks = rsa_fixture()
    with pytest.raises(JwtValidationError):
        verify_token_with_jwks(
            token,
            jwks,
            "http://issuer.test",
            "ia-api",
        )
