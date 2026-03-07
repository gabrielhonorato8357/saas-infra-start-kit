"""Wallet model."""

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


class Wallet(Document):
    """Wallet — customer balance and usage."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    customer_id: Indexed(str, unique=True)
    credit_balance: Decimal = Field(default=Decimal("0"))

    @field_validator("credit_balance", mode="before")
    @classmethod
    def _credit_balance_decimal(cls, v):
        return _to_decimal(v) if v is not None else Decimal("0")
    usage_balance: dict = Field(default_factory=dict)
    billing_cycle_start: date
    billing_cycle_end: date
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "wallets"
