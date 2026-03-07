"""API key routes — create, list, revoke."""

import os

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from api.errors import APIError
from api.middleware.auth import get_api_key, get_optional_tenant_context, get_tenant_context
from models.tenant import Tenant
from services.api_key_service import create_api_key, list_api_keys, revoke_api_key

router = APIRouter(prefix="/tenants/{tenant_id}/api-keys", tags=["api-keys"])


class APIKeyCreate(BaseModel):
    """Create API key request."""

    name: str | None = None


class APIKeyCreateResponse(BaseModel):
    """Create API key response — plain key shown only once."""

    key: str
    id: str
    name: str | None


class APIKeyResponse(BaseModel):
    """API key list item (no plain key)."""

    id: str
    name: str | None
    created_at: str


async def _verify_tenant(tenant_id: str, context: dict) -> None:
    """Verify tenant exists and caller can access it (operator or tenant scope match)."""
    if not context.get("is_operator") and context.get("tenant_id") != tenant_id:
        raise APIError(status_code=403, code="forbidden", message="Tenant scope mismatch")
    tenant = await Tenant.find_one(Tenant.id == tenant_id)
    if not tenant:
        raise APIError(status_code=404, code="not_found", message="Tenant not found")


@router.post("", response_model=APIKeyCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key_route(
    tenant_id: str,
    body: APIKeyCreate | None = None,
    context: dict | None = Depends(get_optional_tenant_context),
):
    """Create API key for tenant. Operator: any tenant; tenant key: own only. No auth when OPERATOR_API_KEY unset."""
    tenant = await Tenant.find_one(Tenant.id == tenant_id)
    if not tenant:
        raise APIError(status_code=404, code="not_found", message="Tenant not found")
    if os.getenv("OPERATOR_API_KEY"):
        if not context:
            raise APIError(status_code=401, code="unauthorized", message="Authentication required")
        if not context.get("is_operator") and context.get("tenant_id") != tenant_id:
            raise APIError(status_code=403, code="forbidden", message="Tenant scope mismatch")
    name = body.name if body else None
    plain, api_key = await create_api_key(tenant_id=tenant_id, name=name)
    return APIKeyCreateResponse(key=plain, id=api_key.id, name=api_key.name)


@router.get("", response_model=list[APIKeyResponse])
async def list_api_keys_route(
    tenant_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """List API keys for tenant (plain keys never returned)."""
    await _verify_tenant(tenant_id, context)
    keys = await list_api_keys(tenant_id=tenant_id)
    return [
        APIKeyResponse(id=k.id, name=k.name, created_at=k.created_at.isoformat())
        for k in keys
    ]


@router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key_route(
    tenant_id: str,
    key_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Revoke (delete) API key."""
    await _verify_tenant(tenant_id, context)
    deleted = await revoke_api_key(tenant_id=tenant_id, key_id=key_id)
    if not deleted:
        raise APIError(status_code=404, code="not_found", message="API key not found")
