"""Analytics routes — GET /v1/analytics (operator only)."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends

from api.errors import APIError
from api.middleware.auth import get_api_key, get_tenant_context
from models.customer import Customer
from models.invoice import Invoice, InvoiceStatus
from models.tenant import Tenant
from models.usage_event import UsageEvent

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _require_operator(context: dict) -> None:
    """Raise 403 if not operator."""
    if not context.get("is_operator"):
        raise APIError(
            status_code=403,
            code="forbidden",
            message="Operator API key required for analytics",
        )


@router.get("")
async def get_analytics(
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Aggregate analytics: tenants, customers, usage events, invoices. Operator only."""
    _require_operator(context)

    tenant_count = await Tenant.find().count()
    customer_count = await Customer.find().count()
    invoice_count = await Invoice.find().count()

    now = datetime.now(timezone.utc)
    day_ago = now - timedelta(days=1)
    events_24h = await UsageEvent.find(UsageEvent.timestamp >= day_ago).count()

    invoices_synced = await Invoice.find(Invoice.status == InvoiceStatus.SYNCED).count()
    invoices_failed = await Invoice.find(Invoice.status == InvoiceStatus.FAILED).count()

    return {
        "tenants": tenant_count,
        "customers": customer_count,
        "invoices_total": invoice_count,
        "invoices_synced": invoices_synced,
        "invoices_failed": invoices_failed,
        "usage_events_24h": events_24h,
    }
