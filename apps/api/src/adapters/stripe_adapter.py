"""Stripe payment adapter — sync customers and invoices to Stripe."""

import asyncio
import os
from decimal import Decimal
from typing import Any

from adapters.payment import PaymentAdapter


def _stripe_amount(amount: Decimal) -> int:
    """Convert dollars to Stripe cents."""
    return int(amount * 100)


class StripeAdapter(PaymentAdapter):
    """Stripe implementation using Stripe SDK."""

    def __init__(self, api_key: str | None = None):
        self._api_key = api_key or os.getenv("STRIPE_SECRET_KEY")
        if not self._api_key:
            raise ValueError("STRIPE_SECRET_KEY required for StripeAdapter")

    def _client(self):
        import stripe

        stripe.api_key = self._api_key
        return stripe

    async def ensure_customer(
        self,
        *,
        customer_id: str,
        tenant_id: str,
        email: str | None = None,
        name: str | None = None,
        metadata: dict[str, str] | None = None,
    ) -> str:
        """Create or retrieve Stripe customer. Returns Stripe customer ID."""

        def _do():
            stripe = self._client()
            meta = metadata or {}
            meta["meterstack_customer_id"] = customer_id
            meta["meterstack_tenant_id"] = tenant_id

            # Search by metadata for existing
            existing = stripe.Customer.list(limit=100)
            for c in existing.auto_paging_iter():
                if c.get("metadata", {}).get("meterstack_customer_id") == customer_id:
                    return c["id"]

            cust = stripe.Customer.create(
                email=email,
                name=name or customer_id,
                metadata=meta,
            )
            return cust["id"]

        return await asyncio.to_thread(_do)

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
        """Create Stripe invoice and finalize. Returns {invoice_id, status}."""

        def _do():
            stripe = self._client()
            meta = metadata or {}
            meta["meterstack_customer_id"] = customer_id
            meta["period_start"] = period_start
            meta["period_end"] = period_end

            if amount <= 0:
                # Zero-amount invoice: create and mark paid
                inv = stripe.Invoice.create(
                    customer=provider_customer_id,
                    metadata=meta,
                    collection_method="send_invoice",
                    days_until_due=0,
                )
                stripe.Invoice.finalize_invoice(inv["id"])
                stripe.Invoice.pay(inv["id"], paid_out_of_band=True)
                return {"invoice_id": inv["id"], "status": "paid"}

            # Add line items
            inv = stripe.Invoice.create(
                customer=provider_customer_id,
                metadata=meta,
                collection_method="charge_automatically",
            )
            for item in line_items:
                stripe.InvoiceItem.create(
                    customer=provider_customer_id,
                    invoice=inv["id"],
                    amount=_stripe_amount(Decimal(str(item.get("amount", 0)))),
                    currency=currency,
                    description=item.get("description", "Usage"),
                )
            stripe.Invoice.finalize_invoice(inv["id"])
            return {"invoice_id": inv["id"], "status": inv.get("status", "open")}

        return await asyncio.to_thread(_do)

    async def sync_invoice_status(self, provider_invoice_id: str) -> str:
        """Fetch Stripe invoice status."""

        def _do():
            stripe = self._client()
            inv = stripe.Invoice.retrieve(provider_invoice_id)
            return inv.get("status", "unknown")

        return await asyncio.to_thread(_do)
