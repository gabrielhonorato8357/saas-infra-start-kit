"""Manual/invoice adapter — self-hosted without Stripe (FR-034).

Stores invoice locally; no sync to payment provider.
Use when STRIPE_SECRET_KEY is not configured.
"""

from decimal import Decimal
from typing import Any

from adapters.payment import PaymentAdapter


class ManualInvoiceAdapter(PaymentAdapter):
    """No-op for provider sync; invoices stay local (draft/finalized only)."""

    async def ensure_customer(
        self,
        *,
        customer_id: str,
        tenant_id: str,
        email: str | None = None,
        name: str | None = None,
        metadata: dict[str, str] | None = None,
    ) -> str:
        """Return customer_id as provider id (no external provider)."""
        return customer_id

    async def create_invoice(
        self,
        *,
        customer_id: str,
        provider_customer_id: str,
        amount: Decimal,
        currency: str = "usd",
        period_start: str,
        period_end: str,
        line_items: list[dict[str, Any]],
        metadata: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """No external sync; return local-only invoice_id for tracking."""
        return {"invoice_id": f"manual_{customer_id}_{period_start}", "status": "finalized"}

    async def sync_invoice_status(self, provider_invoice_id: str) -> str:
        """Manual adapter has no provider; return finalized."""
        return "finalized"
