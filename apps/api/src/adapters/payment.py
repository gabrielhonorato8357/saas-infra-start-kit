"""Payment provider adapter interface — pluggable per FR-021.

Implementations: Stripe (cloud), Manual (self-hosted without payment provider).
"""

from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Any


class PaymentAdapter(ABC):
    """Abstract payment provider adapter."""

    @abstractmethod
    async def ensure_customer(
        self,
        *,
        customer_id: str,
        tenant_id: str,
        email: str | None = None,
        name: str | None = None,
        metadata: dict[str, str] | None = None,
    ) -> str:
        """Create or retrieve provider customer ID. Returns provider customer id."""
        ...

    @abstractmethod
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
        """Create invoice in provider. Returns {invoice_id, status} or raises on failure."""
        ...

    @abstractmethod
    async def sync_invoice_status(self, provider_invoice_id: str) -> str:
        """Fetch current status from provider. Returns status string (e.g. paid, open, void)."""
        ...
