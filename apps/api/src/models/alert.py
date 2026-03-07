"""Alert model — budget/limit event for webhook delivery (FR-019)."""

import enum
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from beanie import Document, Indexed
from pydantic import ConfigDict, Field


def _to_decimal(v):
    """Convert Decimal128 or other numeric to Decimal."""
    if hasattr(v, "to_decimal"):
        return v.to_decimal()
    return Decimal(str(v)) if v is not None else Decimal("0")


class AlertType(str, enum.Enum):
    """Alert type enum."""

    USAGE_THRESHOLD = "usage_threshold"
    LIMIT_EXCEEDED = "limit_exceeded"


class Alert(Document):
    """Alert — event-driven notification for webhook delivery."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    customer_id: Indexed(str)
    type: AlertType
    threshold: float | None = None
    payload: dict = Field(default_factory=dict)
    delivered_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "alerts"
        indexes = [
            [("customer_id", 1), ("type", 1), ("threshold", 1), ("created_at", -1)],
        ]
