"""Tenant model."""

from datetime import datetime, timezone
from uuid import uuid4

from beanie import Document, Indexed
from pydantic import ConfigDict, Field


class Tenant(Document):
    """Tenant — top-level multi-tenant scope."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    name: str
    slug: Indexed(str, unique=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "tenants"
