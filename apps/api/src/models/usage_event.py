"""UsageEvent model — per data-model.md."""

import enum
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


class UsageEventStatus(str, enum.Enum):
    """Usage event processing status."""

    PENDING = "pending"
    RECORDED = "recorded"
    REJECTED = "rejected"


class UsageEvent(Document):
    """UsageEvent — single occurrence of usage for idempotent ingestion."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    tenant_id: Indexed(str)
    customer_id: Indexed(str)
    meter_name: Indexed(str)
    quantity: Decimal
    provider: str | None = None
    model: str | None = None
    event_id: str
    timestamp: datetime
    metadata: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: UsageEventStatus = UsageEventStatus.PENDING

    @field_validator("quantity", mode="before")
    @classmethod
    def _quantity_decimal(cls, v):
        return _to_decimal(v) if v is not None else Decimal("0")

    class Settings:
        name = "usage_events"
        indexes = [
            [("tenant_id", 1), ("event_id", 1)],
            [("tenant_id", 1), ("customer_id", 1), ("meter_name", 1), ("timestamp", 1)],
        ]
