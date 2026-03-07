"""Replay routes — event replay for billing correctness (FR-036)."""

from datetime import date
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from api.errors import APIError
from api.middleware.auth import get_api_key, get_tenant_context
from models.tenant import Tenant
from services.replay_service import replay_usage_for_customer, replay_usage_for_tenant

router = APIRouter(prefix="/tenants/{tenant_id}/replay", tags=["replay"])


def _require_operator(context: dict) -> None:
    """Raise 403 if not operator."""
    if not context.get("is_operator"):
        raise APIError(
            status_code=403,
            code="forbidden",
            message="Operator API key required for replay",
        )


class ReplayBody(BaseModel):
    """Replay request body."""

    period_start: str  # YYYY-MM-DD
    period_end: str  # YYYY-MM-DD
    customer_id: str | None = None  # If set, replay only this customer


@router.post("")
async def trigger_replay(
    tenant_id: str,
    body: ReplayBody,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Replay usage events to recompute wallet.usage_balance. Idempotent. Operator only."""
    _require_operator(context)
    tenant = await Tenant.find_one(Tenant.id == tenant_id)
    if not tenant:
        raise APIError(status_code=404, code="not_found", message="Tenant not found")

    try:
        period_start = date.fromisoformat(body.period_start)
        period_end = date.fromisoformat(body.period_end)
    except ValueError:
        raise APIError(
            status_code=400,
            code="invalid",
            message="period_start and period_end must be YYYY-MM-DD",
        )
    if period_start > period_end:
        raise APIError(
            status_code=400,
            code="invalid",
            message="period_start must be before or equal to period_end",
        )

    if body.customer_id:
        result = await replay_usage_for_customer(
            tenant_id, body.customer_id, period_start, period_end
        )
        return {"results": [result]}
    else:
        results = await replay_usage_for_tenant(tenant_id, period_start, period_end)
        return {"results": results}
