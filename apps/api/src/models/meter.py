"""Meter model."""

import enum
from datetime import datetime, timezone
from uuid import uuid4

from beanie import Document, Indexed
from pydantic import ConfigDict, Field


class MeterType(str, enum.Enum):
    """Meter type enum."""

    TOKEN_COUNT = "token_count"
    REQUEST_COUNT = "request_count"
    COMPUTE_TIME = "compute_time"
    CUSTOM = "custom"


class Meter(Document):
    """Meter — usage unit definition (from YAML config)."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    tenant_id: Indexed(str)
    name: str
    type: MeterType
    unit: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "meters"
