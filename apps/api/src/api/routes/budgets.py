"""Budget routes — create/update/delete customer budget (FR-017, FR-018)."""

from decimal import Decimal

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from api.errors import APIError
from api.middleware.auth import get_api_key, get_tenant_context
from models.budget import Budget
from models.customer import Customer
from models.tenant import Tenant

router = APIRouter(prefix="/tenants/{tenant_id}/customers", tags=["budgets"])


class BudgetCreate(BaseModel):
    """Create or update budget request."""

    cap: Decimal = Field(gt=0)
    alert_thresholds: list[float] = Field(default_factory=list)


class BudgetResponse(BaseModel):
    """Budget response."""

    id: str
    customer_id: str
    cap: float
    alert_thresholds: list[float]
    created_at: str


async def _verify_customer(tenant_id: str, customer_id: str, context: dict) -> None:
    if not context.get("is_operator") and context.get("tenant_id") != tenant_id:
        raise APIError(status_code=403, code="forbidden", message="Tenant scope mismatch")
    tenant = await Tenant.find_one(Tenant.id == tenant_id)
    if not tenant:
        raise APIError(status_code=404, code="not_found", message="Tenant not found")
    customer = await Customer.find_one(
        Customer.id == customer_id,
        Customer.tenant_id == tenant_id,
    )
    if not customer:
        raise APIError(status_code=404, code="not_found", message="Customer not found")


@router.put("/{customer_id}/budget", response_model=BudgetResponse)
async def upsert_budget(
    tenant_id: str,
    customer_id: str,
    body: BudgetCreate,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Create or update budget for customer. One budget per customer."""
    await _verify_customer(tenant_id, customer_id, context)

    budget = await Budget.find_one(Budget.customer_id == customer_id)
    if budget:
        budget.cap = body.cap
        budget.alert_thresholds = body.alert_thresholds
        await budget.save()
    else:
        budget = Budget(
            customer_id=customer_id,
            cap=body.cap,
            alert_thresholds=body.alert_thresholds,
        )
        await budget.insert()

    return BudgetResponse(
        id=budget.id,
        customer_id=budget.customer_id,
        cap=float(budget.cap),
        alert_thresholds=budget.alert_thresholds,
        created_at=budget.created_at.isoformat(),
    )


@router.get("/{customer_id}/budget", response_model=BudgetResponse | None)
async def get_budget(
    tenant_id: str,
    customer_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Get budget for customer, or null if none."""
    await _verify_customer(tenant_id, customer_id, context)

    budget = await Budget.find_one(Budget.customer_id == customer_id)
    if not budget:
        return None
    return BudgetResponse(
        id=budget.id,
        customer_id=budget.customer_id,
        cap=float(budget.cap),
        alert_thresholds=budget.alert_thresholds,
        created_at=budget.created_at.isoformat(),
    )


@router.delete("/{customer_id}/budget", status_code=status.HTTP_204_NO_CONTENT)
async def delete_budget(
    tenant_id: str,
    customer_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Remove budget from customer."""
    await _verify_customer(tenant_id, customer_id, context)

    budget = await Budget.find_one(Budget.customer_id == customer_id)
    if budget:
        await budget.delete()
