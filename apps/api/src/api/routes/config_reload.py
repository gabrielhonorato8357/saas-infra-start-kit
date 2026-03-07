"""Config reload — POST /v1/config/reload to re-sync YAML to DB (operator only)."""

from fastapi import APIRouter, Depends

from api.errors import APIError
from api.middleware.auth import get_api_key, get_tenant_context
from config.meter_loader import load_meters
from config.plan_loader import load_plans
from services.tenant_service import sync_meters_to_tenants, sync_plans_to_tenants

router = APIRouter(prefix="/config", tags=["config"])


def _require_operator(context: dict) -> None:
    """Raise 403 if not operator."""
    if not context.get("is_operator"):
        raise APIError(
            status_code=403,
            code="forbidden",
            message="Operator API key required for config reload",
        )


@router.post("/reload")
async def reload_config(
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Reload plans and meters from YAML config and sync to all tenants. Operator only."""
    _require_operator(context)
    plans_synced = 0
    meters_synced = 0
    errors = []

    try:
        plans = load_plans()
        for plan_data in plans:
            plan_id = plan_data.get("id")
            if plan_id:
                await sync_plans_to_tenants(plan_id, plan_data)
                plans_synced += 1
    except Exception as e:
        errors.append(f"plans: {e}")

    try:
        meters = load_meters()
        await sync_meters_to_tenants(meters)
        meters_synced = len(meters)
    except Exception as e:
        errors.append(f"meters: {e}")

    if errors:
        raise APIError(
            status_code=500,
            code="config_reload_error",
            message="Config reload completed with errors",
            details={"errors": errors, "plans_synced": plans_synced, "meters_synced": meters_synced},
        )

    return {
        "reloaded": True,
        "plans_synced": plans_synced,
        "meters_synced": meters_synced,
    }
