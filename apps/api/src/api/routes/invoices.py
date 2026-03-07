"""Invoice routes — GET /v1/tenants/{id}/customers/{id}/invoices, GET /v1/tenants/{id}/invoices/{id}."""

from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from api.errors import APIError
from api.middleware.auth import get_api_key, get_tenant_context
from models.customer import Customer
from models.invoice import Invoice

router = APIRouter(tags=["invoices"])


def _to_float(v) -> float:
    """Convert Decimal to float for JSON."""
    if hasattr(v, "to_decimal"):
        return float(v.to_decimal())
    return float(v) if v is not None else 0.0


class InvoiceLineItem(BaseModel):
    """Line item in invoice."""

    meter_name: str
    quantity: float
    amount: float
    description: str | None = None


class InvoiceResponse(BaseModel):
    """Invoice response per contracts/rest-api.md."""

    id: str
    customer_id: str
    period_start: str
    period_end: str
    subtotal: float
    credits_applied: float
    amount_due: float
    status: str
    line_items: list[InvoiceLineItem]
    created_at: str


async def _verify_tenant(tenant_id: str, context: dict) -> None:
    """Verify tenant scope."""
    if not context.get("is_operator") and context.get("tenant_id") != tenant_id:
        raise APIError(status_code=403, code="forbidden", message="Tenant scope mismatch")


@router.get("/tenants/{tenant_id}/customers/{customer_id}/invoices", response_model=list[InvoiceResponse])
async def list_customer_invoices(
    tenant_id: str,
    customer_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """List invoices for customer. Read-only; generation triggered by worker."""
    await _verify_tenant(tenant_id, context)
    customer = await Customer.find_one(
        Customer.id == customer_id,
        Customer.tenant_id == tenant_id,
    )
    if not customer:
        raise APIError(status_code=404, code="not_found", message="Customer not found")

    invoices = await Invoice.find(Invoice.customer_id == customer_id).sort("-period_start").to_list()
    return [
        InvoiceResponse(
            id=inv.id,
            customer_id=inv.customer_id,
            period_start=inv.period_start.isoformat(),
            period_end=inv.period_end.isoformat(),
            subtotal=_to_float(inv.subtotal),
            credits_applied=_to_float(inv.credits_applied),
            amount_due=_to_float(inv.amount_due),
            status=inv.status.value,
            line_items=[
                InvoiceLineItem(
                    meter_name=li.get("meter_name", ""),
                    quantity=float(li.get("quantity", 0)),
                    amount=float(li.get("amount", 0)),
                    description=li.get("description"),
                )
                for li in inv.line_items
            ],
            created_at=inv.created_at.isoformat(),
        )
        for inv in invoices
    ]


@router.get("/tenants/{tenant_id}/invoices/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    tenant_id: str,
    invoice_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Get invoice by ID. Tenant isolation via customer lookup."""
    await _verify_tenant(tenant_id, context)
    inv = await Invoice.find_one(Invoice.id == invoice_id)
    if not inv:
        raise APIError(status_code=404, code="not_found", message="Invoice not found")
    customer = await Customer.find_one(
        Customer.id == inv.customer_id,
        Customer.tenant_id == tenant_id,
    )
    if not customer:
        raise APIError(status_code=404, code="not_found", message="Invoice not found")

    return InvoiceResponse(
        id=inv.id,
        customer_id=inv.customer_id,
        period_start=inv.period_start.isoformat(),
        period_end=inv.period_end.isoformat(),
        subtotal=_to_float(inv.subtotal),
        credits_applied=_to_float(inv.credits_applied),
        amount_due=_to_float(inv.amount_due),
        status=inv.status.value,
        line_items=[
            InvoiceLineItem(
                meter_name=li.get("meter_name", ""),
                quantity=float(li.get("quantity", 0)),
                amount=float(li.get("amount", 0)),
                description=li.get("description"),
            )
            for li in inv.line_items
        ],
        created_at=inv.created_at.isoformat(),
    )
