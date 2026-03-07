"""Plan model."""

import enum
from datetime import datetime, timezone
from uuid import uuid4

from beanie import Document, Indexed
from pydantic import ConfigDict, Field


class PricingModel(str, enum.Enum):
    """Pricing model enum."""

    FLAT = "flat"
    PER_UNIT = "per_unit"
    TIERED = "tiered"
    VOLUME = "volume"
    PREPAID = "prepaid"


class Plan(Document):
    """Plan — pricing plan (from YAML config)."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    tenant_id: Indexed(str)
    name: str
    pricing_model: PricingModel
    provider: str | None = None
    pricing_config: dict = Field(default_factory=dict)
    entitlements: dict = Field(default_factory=dict)
    free_tier: dict | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "plans"
