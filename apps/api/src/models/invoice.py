"""Invoice model — per data-model.md.

State: draft → finalized → synced | failed.
FR-024; retry on sync failure (Edge Case).
"""

import enum
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from beanie import Document, Indexed
from pydantic import ConfigDict, Field, field_validator


def _to_decimal(v):
    """Convert Decimal128 or other numeric to Decimal."""
    if hasattr(v, "to_decimal"):
        return v.to_decimal()
    return Decimal(str(v)) if v is not None else Decimal("0")


class InvoiceStatus(str, enum.Enum):
    """Invoice state for transitions."""

    DRAFT = "draft"
    FINALIZED = "finalized"
    SYNCED = "synced"
    FAILED = "failed"


class Invoice(Document):
    """Invoice — billing period usage, pricing, and provider sync."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    customer_id: Indexed(str)
    period_start: date
    period_end: date
    subtotal: Decimal = Field(default=Decimal("0"))
    credits_applied: Decimal = Field(default=Decimal("0"))
    amount_due: Decimal = Field(default=Decimal("0"))
    status: InvoiceStatus = InvoiceStatus.DRAFT
    provider_invoice_id: str | None = None
    line_items: list[dict] = Field(default_factory=list)
    sync_attempts: int = Field(default=0)
    last_sync_error: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("subtotal", "credits_applied", "amount_due", mode="before")
    @classmethod
    def _decimal_fields(cls, v):
        return _to_decimal(v) if v is not None else Decimal("0")

    class Settings:
        name = "invoices"
        indexes = [
            [("customer_id", 1), ("period_start", 1), ("period_end", 1)],
        ]
