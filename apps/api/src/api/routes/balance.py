"""Balance routes — GET /v1/tenants/{id}/customers/{id}/balance, POST credits."""

from decimal import Decimal

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from api.errors import APIError
from api.middleware.auth import get_api_key, get_tenant_context
from models.customer import Customer
from models.plan import Plan
from models.wallet import Wallet
from services.pricing_service import calculate_cost_from_usage_balance

router = APIRouter(prefix="/tenants/{tenant_id}/customers", tags=["balance"])


def _verify_tenant(tenant_id: str, context: dict) -> None:
    """Raise 403 if tenant scope mismatch (non-operator accessing other tenant)."""
    if not context.get("is_operator") and context.get("tenant_id") != tenant_id:
        raise APIError(
            status_code=403,
            code="forbidden",
            message="Tenant scope mismatch",
        )


class AddCreditsBody(BaseModel):
    """Request body for adding credits."""

    amount: float = Field(gt=0, description="Amount in currency units (e.g. USD)")


class BalanceResponse(BaseModel):
    """Balance response per contracts/rest-api.md."""

    customer_id: str
    credit_balance: float
    usage: dict
    billing_cycle: dict
    estimated_cost: float | None = None


@router.get("/{customer_id}/balance", response_model=BalanceResponse)
async def get_balance(
    tenant_id: str,
    customer_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Get customer balance (credit, usage per meter, billing cycle)."""
    if not context.get("is_operator") and context.get("tenant_id") != tenant_id:
        raise APIError(status_code=403, code="forbidden", message="Tenant scope mismatch")
    customer = await Customer.find_one(
        Customer.id == customer_id,
        Customer.tenant_id == tenant_id,
    )
    if not customer:
        raise APIError(status_code=404, code="not_found", message="Customer not found")
    wallet = await Wallet.find_one(Wallet.customer_id == customer_id)
    if not wallet:
        raise APIError(status_code=404, code="not_found", message="Wallet not found")
    def _normalize_usage(val):
        if isinstance(val, dict):
            return {k: float(v) for k, v in val.items()}
        return float(val) if val else 0.0

    usage_out = {}
    for k, v in wallet.usage_balance.items():
        usage_out[k] = _normalize_usage(v)

    estimated_cost = None
    plan = await Plan.find_one(Plan.id == customer.plan_id)
    if plan:
        cost_decimal = calculate_cost_from_usage_balance(
            wallet.usage_balance,
            plan_provider=plan.provider,
            plan_pricing_config=plan.pricing_config,
            plan_pricing_model=plan.pricing_model.value,
            plan_free_tier=plan.free_tier,
        )
        estimated_cost = float(cost_decimal)

    return BalanceResponse(
        customer_id=customer_id,
        credit_balance=float(wallet.credit_balance),
        usage=usage_out,
        billing_cycle={
            "start": wallet.billing_cycle_start.isoformat(),
            "end": wallet.billing_cycle_end.isoformat(),
        },
        estimated_cost=estimated_cost,
    )


@router.post("/{customer_id}/credits", status_code=status.HTTP_200_OK)
async def add_credits(
    tenant_id: str,
    customer_id: str,
    body: AddCreditsBody,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Add prepaid credits to customer wallet. Operator or tenant-scoped."""
    _verify_tenant(tenant_id, context)
    customer = await Customer.find_one(
        Customer.id == customer_id,
        Customer.tenant_id == tenant_id,
    )
    if not customer:
        raise APIError(status_code=404, code="not_found", message="Customer not found")
    wallet = await Wallet.find_one(Wallet.customer_id == customer_id)
    if not wallet:
        raise APIError(status_code=404, code="not_found", message="Wallet not found")

    amount = Decimal(str(body.amount))
    wallet.credit_balance = wallet.credit_balance + amount
    await wallet.save()

    return {
        "customer_id": customer_id,
        "credit_balance": float(wallet.credit_balance),
        "amount_added": float(amount),
    }
