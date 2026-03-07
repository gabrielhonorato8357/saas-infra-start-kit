"""Plans routes — GET /v1/tenants/{id}/plans (list plans for tenant)."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from api.errors import APIError
from api.middleware.auth import get_api_key, get_tenant_context
from models.plan import Plan
from models.tenant import Tenant

router = APIRouter(prefix="/tenants/{tenant_id}/plans", tags=["plans"])


class PlanResponse(BaseModel):
    """Plan list item."""

    id: str
    name: str
    pricing_model: str
    provider: str | None = None


@router.get("", response_model=list[PlanResponse])
async def list_plans(
    tenant_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """List plans for tenant (for selecting plan_id when creating customers)."""
    if not context.get("is_operator") and context.get("tenant_id") != tenant_id:
        raise APIError(status_code=403, code="forbidden", message="Tenant scope mismatch")
    tenant = await Tenant.find_one(Tenant.id == tenant_id)
    if not tenant:
        raise APIError(status_code=404, code="not_found", message="Tenant not found")
    plans = await Plan.find(Plan.tenant_id == tenant_id).to_list()
    return [
        PlanResponse(id=p.id, name=p.name, pricing_model=p.pricing_model.value, provider=p.provider)
        for p in plans
    ]
