"""Authentication service — password hashing and JWT helpers."""

import base64
import hashlib
import hmac
import json
import os
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from api.errors import APIError

JWT_ALGORITHM = "HS256"
PASSWORD_ITERATIONS = 210_000


def hash_password(password: str) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt,
        PASSWORD_ITERATIONS,
    )
    return (
        f"pbkdf2_sha256${PASSWORD_ITERATIONS}$"
        f"{_b64encode(salt)}${_b64encode(digest)}"
    )


def verify_password(password: str, password_hash: str | None) -> bool:
    """Verify a password against a stored PBKDF2 hash."""
    if not password_hash:
        return False
    try:
        scheme, iterations, salt, digest = password_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            _b64decode(salt),
            int(iterations),
        )
        return hmac.compare_digest(candidate, _b64decode(digest))
    except Exception:
        return False


def create_access_token(
    *,
    subject: str,
    expires_delta: timedelta | None = None,
    claims: dict[str, Any] | None = None,
) -> tuple[str, int]:
    """Create a signed HS256 JWT."""
    expires_delta = expires_delta or timedelta(minutes=_jwt_expiry_minutes())
    expires_at = datetime.now(UTC) + expires_delta
    expires_ts = int(expires_at.timestamp())
    payload = {
        "sub": subject,
        "iat": int(datetime.now(UTC).timestamp()),
        "exp": expires_ts,
        **(claims or {}),
    }
    header = {"alg": JWT_ALGORITHM, "typ": "JWT"}
    signing_input = (
        f"{_b64encode_json(header)}.{_b64encode_json(payload)}"
    )
    signature = _sign(signing_input)
    return f"{signing_input}.{signature}", expires_ts


def decode_access_token(token: str) -> dict[str, Any]:
    """Validate and decode an HS256 JWT."""
    try:
        header_b64, payload_b64, signature = token.split(".", 2)
    except ValueError as exc:
        raise APIError(status_code=401, code="unauthorized", message="Invalid token") from exc

    signing_input = f"{header_b64}.{payload_b64}"
    expected_signature = _sign(signing_input)
    if not hmac.compare_digest(signature, expected_signature):
        raise APIError(status_code=401, code="unauthorized", message="Invalid token")

    header = json.loads(_b64decode(header_b64))
    if header.get("alg") != JWT_ALGORITHM:
        raise APIError(status_code=401, code="unauthorized", message="Invalid token")

    payload = json.loads(_b64decode(payload_b64))
    expires_at = payload.get("exp")
    if not isinstance(expires_at, int) or expires_at < int(datetime.now(UTC).timestamp()):
        raise APIError(status_code=401, code="unauthorized", message="Token expired")
    return payload


def _jwt_secret() -> str:
    return os.getenv("JWT_SECRET_KEY") or os.getenv("OPERATOR_API_KEY") or "dev-secret-change-me"


def _jwt_expiry_minutes() -> int:
    return int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "60"))


def _sign(signing_input: str) -> str:
    digest = hmac.new(
        _jwt_secret().encode(),
        signing_input.encode(),
        hashlib.sha256,
    ).digest()
    return _b64encode(digest)


def _b64encode_json(data: dict[str, Any]) -> str:
    return _b64encode(json.dumps(data, separators=(",", ":")).encode())


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)
