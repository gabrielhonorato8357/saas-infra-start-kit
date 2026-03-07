"""Entitlement routes — POST /v1/tenants/{id}/customers/{id}/check-entitlement."""

from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from api.errors import APIError
from api.middleware.auth import get_api_key, get_tenant_context
from models.customer import Customer
from models.plan import Plan
from models.wallet import Wallet
from services.entitlement_service import (
    _get_meter_usage,
    check_hard_limit,
)

router = APIRouter(prefix="/tenants/{tenant_id}/customers", tags=["entitlements"])


class CheckEntitlementRequest(BaseModel):
    """Check entitlement request per contracts/rest-api.md."""

    meter_name: str
    quantity: float = Field(ge=0, description="Quantity to check")


class CheckEntitlementAllowed(BaseModel):
    """Response when allowed."""

    allowed: bool = True
    remaining: float | None = None


class CheckEntitlementBlocked(BaseModel):
    """Response when blocked."""

    allowed: bool = False
    reason: str


async def _verify_customer(tenant_id: str, customer_id: str, context: dict) -> Customer:
    """Verify tenant scope and return customer."""
    if not context.get("is_operator") and context.get("tenant_id") != tenant_id:
        raise APIError(status_code=403, code="forbidden", message="Tenant scope mismatch")
    customer = await Customer.find_one(
        Customer.id == customer_id,
        Customer.tenant_id == tenant_id,
    )
    if not customer:
        raise APIError(status_code=404, code="not_found", message="Customer not found")
    return customer


@router.post("/{customer_id}/check-entitlement")
async def check_entitlement(
    tenant_id: str,
    customer_id: str,
    body: CheckEntitlementRequest,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Check if customer can consume quantity on meter (hard limit, plan entitlements)."""
    customer = await _verify_customer(tenant_id, customer_id, context)
    wallet = await Wallet.find_one(Wallet.customer_id == customer_id)
    if not wallet:
        raise APIError(status_code=404, code="not_found", message="Wallet not found")
    plan = await Plan.find_one(Plan.id == customer.plan_id)
    entitlements = plan.entitlements if plan else {}

    quantity_decimal = Decimal(str(body.quantity))
    allowed, reason = check_hard_limit(
        meter_name=body.meter_name,
        quantity=quantity_decimal,
        usage_balance=wallet.usage_balance,
        entitlements=entitlements,
    )

    if not allowed:
        return CheckEntitlementBlocked(
            allowed=False,
            reason="hard_limit_exceeded",
        )

    remaining = None
    limits = entitlements.get(body.meter_name) if isinstance(entitlements, dict) else None
    if limits and isinstance(limits, dict) and limits.get("hard_limit") is not None:
        hard = Decimal(str(limits["hard_limit"]))
        current = _get_meter_usage(wallet.usage_balance, body.meter_name)
        rem = hard - current - quantity_decimal
        remaining = float(rem) if rem >= 0 else 0.0

    return CheckEntitlementAllowed(allowed=True, remaining=remaining)
