"""Tenant routes — POST/GET/PATCH/DELETE /v1/tenants."""

import os

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from api.errors import APIError
from api.middleware.auth import get_api_key, get_optional_tenant_context, get_tenant_context
from models.tenant import Tenant
from services.tenant_service import (
    create_tenant as create_tenant_svc,
    delete_tenant as delete_tenant_svc,
    get_tenant as get_tenant_svc,
    list_tenants_for_context,
    update_tenant as update_tenant_svc,
)

router = APIRouter(prefix="/tenants", tags=["tenants"])


def _require_operator_or_tenant(context: dict, tenant_id: str) -> None:
    """Raise 403 if context cannot access the given tenant."""
    if context.get("is_operator"):
        return
    if context.get("tenant_id") != tenant_id:
        raise APIError(status_code=403, code="forbidden", message="Tenant scope mismatch")


class TenantCreate(BaseModel):
    """Create tenant request."""

    name: str
    slug: str


class TenantUpdate(BaseModel):
    """Update tenant request."""

    name: str | None = None
    slug: str | None = None


class TenantResponse(BaseModel):
    """Tenant response."""

    id: str
    name: str
    slug: str


@router.post("", response_model=TenantResponse, status_code=status.HTTP_201_CREATED)
async def create_tenant(
    body: TenantCreate,
    context: dict | None = Depends(get_optional_tenant_context),
):
    """Create tenant. Operator key required when OPERATOR_API_KEY set; else unauthenticated bootstrap."""
    if os.getenv("OPERATOR_API_KEY"):
        if not context or not context.get("is_operator"):
            raise APIError(status_code=403, code="forbidden", message="Operator key required")
    existing = await Tenant.find_one({"slug": body.slug})
    if existing:
        raise APIError(status_code=409, code="conflict", message="Tenant slug already exists")
    tenant = await create_tenant_svc(name=body.name, slug=body.slug)
    return TenantResponse(id=tenant.id, name=tenant.name, slug=tenant.slug)


@router.get("", response_model=list[TenantResponse])
async def list_tenants(
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """List tenants visible to caller (operator sees all; tenant-scoped returns single tenant)."""
    tenants = await list_tenants_for_context(
        tenant_id=context.get("tenant_id"),
        is_operator=context.get("is_operator", False),
    )
    return [TenantResponse(id=t.id, name=t.name, slug=t.slug) for t in tenants]


@router.get("/{tenant_id}", response_model=TenantResponse)
async def get_tenant(
    tenant_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Get tenant by id. Operator or tenant scope match."""
    _require_operator_or_tenant(context, tenant_id)
    tenant = await get_tenant_svc(tenant_id)
    if not tenant:
        raise APIError(status_code=404, code="not_found", message="Tenant not found")
    return TenantResponse(id=tenant.id, name=tenant.name, slug=tenant.slug)


@router.patch("/{tenant_id}", response_model=TenantResponse)
async def patch_tenant(
    tenant_id: str,
    body: TenantUpdate,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Update tenant. Operator or tenant scope match."""
    _require_operator_or_tenant(context, tenant_id)
    updates = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    tenant = await update_tenant_svc(tenant_id, **updates)
    if not tenant:
        raise APIError(status_code=404, code="not_found", message="Tenant not found")
    return TenantResponse(id=tenant.id, name=tenant.name, slug=tenant.slug)


@router.delete("/{tenant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tenant(
    tenant_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Delete tenant and cascade. Operator or tenant scope match."""
    _require_operator_or_tenant(context, tenant_id)
    deleted = await delete_tenant_svc(tenant_id)
    if not deleted:
        raise APIError(status_code=404, code="not_found", message="Tenant not found")
