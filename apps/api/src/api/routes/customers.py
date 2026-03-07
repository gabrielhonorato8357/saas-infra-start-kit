"""Customer routes — POST/GET/PATCH/DELETE /v1/tenants/{tenant_id}/customers."""

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from api.errors import APIError
from api.middleware.auth import get_api_key, get_tenant_context
from models.tenant import Tenant
from services.tenant_service import (
    create_customer as create_customer_svc,
    delete_customer as delete_customer_svc,
    get_customer as get_customer_svc,
    list_customers,
    update_customer as update_customer_svc,
)

router = APIRouter(prefix="/tenants/{tenant_id}/customers", tags=["customers"])


class CustomerCreate(BaseModel):
    """Create customer request."""

    external_id: str
    plan_id: str
    name: str | None = None
    email: str | None = None


class CustomerUpdate(BaseModel):
    """Update customer request."""

    external_id: str | None = None
    plan_id: str | None = None
    name: str | None = None
    email: str | None = None


class CustomerResponse(BaseModel):
    """Customer response."""

    id: str
    tenant_id: str
    plan_id: str
    external_id: str
    name: str | None
    email: str | None


async def _verify_tenant(tenant_id: str, context: dict) -> None:
    """Verify tenant exists and caller can access it (operator or tenant scope match)."""
    if not context.get("is_operator") and context.get("tenant_id") != tenant_id:
        raise APIError(status_code=403, code="forbidden", message="Tenant scope mismatch")
    tenant = await Tenant.find_one(Tenant.id == tenant_id)
    if not tenant:
        raise APIError(status_code=404, code="not_found", message="Tenant not found")


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
async def create_customer(
    tenant_id: str,
    body: CustomerCreate,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Create a new customer under tenant. Creates Wallet on creation."""
    await _verify_tenant(tenant_id, context)
    customer = await create_customer_svc(
        tenant_id=tenant_id,
        external_id=body.external_id,
        plan_id=body.plan_id,
        name=body.name,
        email=body.email,
    )
    if not customer:
        raise APIError(status_code=400, code="invalid_plan", message="Plan not found")
    return CustomerResponse(
        id=customer.id,
        tenant_id=customer.tenant_id,
        plan_id=customer.plan_id,
        external_id=customer.external_id,
        name=customer.name,
        email=customer.email,
    )


@router.get("", response_model=list[CustomerResponse])
async def list_customers_route(
    tenant_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """List customers for tenant."""
    await _verify_tenant(tenant_id, context)
    customers = await list_customers(tenant_id)
    return [
        CustomerResponse(
            id=c.id,
            tenant_id=c.tenant_id,
            plan_id=c.plan_id,
            external_id=c.external_id,
            name=c.name,
            email=c.email,
        )
        for c in customers
    ]


@router.get("/{customer_id}", response_model=CustomerResponse)
async def get_customer(
    tenant_id: str,
    customer_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Get customer by id."""
    await _verify_tenant(tenant_id, context)
    customer = await get_customer_svc(tenant_id, customer_id)
    if not customer:
        raise APIError(status_code=404, code="not_found", message="Customer not found")
    return CustomerResponse(
        id=customer.id,
        tenant_id=customer.tenant_id,
        plan_id=customer.plan_id,
        external_id=customer.external_id,
        name=customer.name,
        email=customer.email,
    )


@router.patch("/{customer_id}", response_model=CustomerResponse)
async def patch_customer(
    tenant_id: str,
    customer_id: str,
    body: CustomerUpdate,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Update customer."""
    await _verify_tenant(tenant_id, context)
    updates = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    customer = await update_customer_svc(tenant_id, customer_id, **updates)
    if not customer:
        raise APIError(status_code=404, code="not_found", message="Customer not found")
    return CustomerResponse(
        id=customer.id,
        tenant_id=customer.tenant_id,
        plan_id=customer.plan_id,
        external_id=customer.external_id,
        name=customer.name,
        email=customer.email,
    )


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_customer(
    tenant_id: str,
    customer_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Delete customer and wallet."""
    await _verify_tenant(tenant_id, context)
    deleted = await delete_customer_svc(tenant_id, customer_id)
    if not deleted:
        raise APIError(status_code=404, code="not_found", message="Customer not found")
