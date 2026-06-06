"""Auth foundation tests that do not require external services."""

from datetime import timedelta

import pytest

from api.errors import APIError
from main import app
from services.auth_service import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_round_trip():
    """Password hashes should verify only the original password."""
    password_hash = hash_password("correct horse battery staple")

    assert password_hash.startswith("pbkdf2_sha256$")
    assert verify_password("correct horse battery staple", password_hash)
    assert not verify_password("wrong password", password_hash)


def test_jwt_round_trip():
    """JWT helper should preserve subject and custom claims."""
    token, expires_at = create_access_token(
        subject="user_123",
        claims={"email": "owner@example.com"},
    )

    payload = decode_access_token(token)

    assert payload["sub"] == "user_123"
    assert payload["email"] == "owner@example.com"
    assert payload["exp"] == expires_at


def test_expired_jwt_is_rejected():
    """Expired JWTs should raise a 401 APIError."""
    token, _ = create_access_token(subject="user_123", expires_delta=timedelta(seconds=-1))

    with pytest.raises(APIError) as exc:
        decode_access_token(token)

    assert exc.value.status_code == 401


def test_auth_routes_are_registered():
    """Register/login/me endpoints should be mounted under /v1."""
    paths = {route.path for route in app.routes}

    assert "/v1/auth/register" in paths
    assert "/v1/auth/login" in paths
    assert "/v1/auth/me" in paths
