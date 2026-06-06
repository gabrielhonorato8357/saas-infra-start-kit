"""API key authentication middleware — hash lookup, tenant scope."""

import os
from typing import Annotated

from fastapi import Depends, Header
from fastapi.security import APIKeyHeader, APIKeyQuery

from api.errors import APIError
from models.user import User
from services.api_key_service import hash_key, lookup_by_hash
from services.auth_service import decode_access_token

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
api_key_query = APIKeyQuery(name="api_key", auto_error=False)


async def get_api_key(
    authorization: Annotated[str | None, Header()] = None,
    x_api_key: Annotated[str | None, Depends(api_key_header)] = None,
    query_key: Annotated[str | None, Depends(api_key_query)] = None,
) -> str:
    """Extract API key from Bearer, X-API-Key header, or api_key query param."""
    key = x_api_key or query_key or (
        authorization[7:] if authorization and authorization.startswith("Bearer ") else None
    )
    if key:
        return key
    raise APIError(status_code=401, code="unauthorized")


async def get_optional_api_key(
    authorization: Annotated[str | None, Header()] = None,
    x_api_key: Annotated[str | None, Depends(api_key_header)] = None,
    query_key: Annotated[str | None, Depends(api_key_query)] = None,
) -> str | None:
    """Extract API key if present. Returns None when missing (for bootstrap endpoints)."""
    key = x_api_key or query_key or (
        authorization[7:] if authorization and authorization.startswith("Bearer ") else None
    )
    return key


def _is_operator_key(api_key: str) -> bool:
    """Check if API key matches OPERATOR_API_KEY env (super-admin)."""
    operator_key = os.getenv("OPERATOR_API_KEY")
    if not operator_key:
        return False
    return api_key == operator_key


async def _resolve_tenant_context(api_key: str | None) -> dict | None:
    """Resolve tenant context from API key. Returns None if api_key is None."""
    if api_key is None:
        return None
    if _is_operator_key(api_key):
        return {"tenant_id": None, "is_operator": True}
    key_hash = hash_key(api_key)
    api_key_model = await lookup_by_hash(key_hash)
    if not api_key_model:
        raise APIError(status_code=401, code="unauthorized")
    return {"tenant_id": api_key_model.tenant_id, "is_operator": False}


async def get_tenant_context(api_key: str = Depends(get_api_key)) -> dict:
    """Look up API key and return tenant context. Raises 401 if invalid/missing key."""
    ctx = await _resolve_tenant_context(api_key)
    return ctx  # api_key is never None from get_api_key


async def get_optional_tenant_context(
    api_key: str | None = Depends(get_optional_api_key),
) -> dict | None:
    """Optional tenant context for bootstrap endpoints. Returns None when no key provided."""
    if api_key is None:
        return None
    return await _resolve_tenant_context(api_key)


def _is_jwt(token: str) -> bool:
    """Return true when token has a JWT-shaped compact serialization."""
    return token.count(".") == 2


async def _resolve_user_context(token: str) -> dict:
    """Resolve JWT user context."""
    payload = decode_access_token(token)
    user_id = payload.get("sub")
    if not isinstance(user_id, str):
        raise APIError(status_code=401, code="unauthorized", message="Invalid token")
    user = await User.find_one(User.id == user_id)
    if not user or not user.is_active:
        raise APIError(status_code=401, code="unauthorized", message="Invalid token")
    return {
        "auth_type": "jwt",
        "user_id": user.id,
        "user": user,
        "is_operator": False,
        "tenant_id": None,
    }


async def get_optional_auth_context(
    api_key: str | None = Depends(get_optional_api_key),
) -> dict | None:
    """Resolve optional auth from either JWT, operator key, or tenant API key."""
    if api_key is None:
        return None
    if _is_jwt(api_key):
        return await _resolve_user_context(api_key)
    context = await _resolve_tenant_context(api_key)
    return {"auth_type": "api_key", **context}


async def get_auth_context(
    context: dict | None = Depends(get_optional_auth_context),
) -> dict:
    """Resolve required auth from either JWT, operator key, or tenant API key."""
    if context is None:
        raise APIError(status_code=401, code="unauthorized")
    return context
