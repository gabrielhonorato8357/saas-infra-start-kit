"""Analytics routes — GET /v1/analytics (operator sees all, tenant sees own)."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends

from api.middleware.auth import get_api_key, get_tenant_context
from models.customer import Customer
from models.invoice import Invoice, InvoiceStatus
from models.tenant import Tenant
from models.usage_event import UsageEvent

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("")
async def get_analytics(
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Aggregate analytics. Operator sees all; tenant key sees own tenant only."""
    is_operator = context.get("is_operator")
    tenant_id = context.get("tenant_id")

    if is_operator:
        tenant_count = await Tenant.find().count()
        customer_count = await Customer.find().count()
        invoice_count = await Invoice.find().count()
        now = datetime.now(timezone.utc)
        day_ago = now - timedelta(days=1)
        events_24h = await UsageEvent.find(UsageEvent.timestamp >= day_ago).count()
        invoices_synced = await Invoice.find(Invoice.status == InvoiceStatus.SYNCED).count()
        invoices_failed = await Invoice.find(Invoice.status == InvoiceStatus.FAILED).count()
    else:
        tenant_count = 1
        customer_count = await Customer.find(Customer.tenant_id == tenant_id).count()
        customers = await Customer.find(Customer.tenant_id == tenant_id).to_list()
        cids = [c.id for c in customers]
        invoice_count = await Invoice.find({"customer_id": {"$in": cids}}).count() if cids else 0
        now = datetime.now(timezone.utc)
        day_ago = now - timedelta(days=1)
        events_24h = await UsageEvent.find(
            UsageEvent.tenant_id == tenant_id,
            UsageEvent.timestamp >= day_ago,
        ).count()
        invoices_synced = await Invoice.find(
            {"customer_id": {"$in": cids}, "status": InvoiceStatus.SYNCED}
        ).count() if cids else 0
        invoices_failed = await Invoice.find(
            {"customer_id": {"$in": cids}, "status": InvoiceStatus.FAILED}
        ).count() if cids else 0

    return {
        "tenants": tenant_count,
        "customers": customer_count,
        "invoices_total": invoice_count,
        "invoices_synced": invoices_synced,
        "invoices_failed": invoices_failed,
        "usage_events_24h": events_24h,
    }
