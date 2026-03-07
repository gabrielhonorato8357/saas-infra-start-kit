"""Config plan routes — CRUD for plan YAML config (operator only)."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from api.errors import APIError
from api.middleware.auth import get_api_key, get_tenant_context
from config.plan_loader import (
    delete_plan as delete_plan_config,
    get_plan_config,
    list_plan_ids,
    save_plan as save_plan_config,
)
from models.customer import Customer
from models.plan import Plan
from services.tenant_service import sync_plans_to_tenants

router = APIRouter(prefix="/config/plans", tags=["config-plans"])


def _require_operator(context: dict) -> None:
    """Raise 403 if not operator."""
    if not context.get("is_operator"):
        raise APIError(
            status_code=403,
            code="forbidden",
            message="Operator API key required for config management",
        )


class PlanConfigUpdate(BaseModel):
    """Plan config body (YAML content as JSON)."""

    model_config = ConfigDict(extra="forbid")

    name: str
    pricing_model: str
    provider: str | None = None
    meters: dict | None = None
    pricing_config: dict | None = None
    entitlements: dict | None = None
    free_tier: dict | None = None


@router.get("")
async def list_config_plans(
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """List plan configs from YAML files. Operator only."""
    _require_operator(context)
    plans = list_plan_ids()
    return [{"id": p["id"], "name": p["name"]} for p in plans]


@router.get("/{plan_id}")
async def get_config_plan(
    plan_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Get plan config by id. Operator only."""
    _require_operator(context)
    plan = get_plan_config(plan_id)
    if not plan:
        raise APIError(status_code=404, code="not_found", message="Plan config not found")
    return plan


@router.put("/{plan_id}")
async def update_config_plan(
    plan_id: str,
    body: PlanConfigUpdate,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Create or update plan config. Persists to YAML and syncs to tenants. Operator only."""
    _require_operator(context)
    data = body.model_dump(exclude_none=True)
    try:
        saved = save_plan_config(plan_id, data)
    except ValueError as e:
        raise APIError(status_code=400, code="invalid", message=str(e))
    except Exception as e:
        raise APIError(status_code=500, code="config_error", message=str(e))

    await sync_plans_to_tenants(plan_id, data)
    return saved


@router.delete("/{plan_id}")
async def remove_config_plan(
    plan_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Delete plan config. Fails if any customer uses a plan with this name. Operator only."""
    _require_operator(context)
    plan = get_plan_config(plan_id)
    if not plan:
        raise APIError(status_code=404, code="not_found", message="Plan config not found")
    plan_name = plan.get("name", plan_id)

    # Check if any customer has a plan with this name
    db_plans = await Plan.find(Plan.name == plan_name).to_list()
    for p in db_plans:
        in_use = await Customer.find_one(Customer.plan_id == p.id)
        if in_use:
            raise APIError(
                status_code=409,
                code="in_use",
                message=f"Plan '{plan_name}' is assigned to customers; reassign or remove first",
            )

    deleted = delete_plan_config(plan_id)
    if not deleted:
        raise APIError(status_code=500, code="config_error", message="Failed to delete plan config")

    for p in db_plans:
        await p.delete()

    return {"deleted": plan_id}
