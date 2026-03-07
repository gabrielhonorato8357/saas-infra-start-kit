"""Budget model — per-customer spend cap and alert thresholds (FR-017, FR-018)."""

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from beanie import Document, Indexed
from pydantic import ConfigDict, Field, field_validator


def _to_decimal(v):
    """Convert Decimal128 or other numeric to Decimal."""
    if hasattr(v, "to_decimal"):
        return v.to_decimal()
    return Decimal(str(v)) if v is not None else Decimal("0")


class Budget(Document):
    """Budget — customer spend cap and alert thresholds."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    customer_id: Indexed(str, unique=True)
    cap: Decimal
    alert_thresholds: list[float] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("cap", mode="before")
    @classmethod
    def _cap_decimal(cls, v):
        return _to_decimal(v) if v is not None else Decimal("0")

    class Settings:
        name = "budgets"
