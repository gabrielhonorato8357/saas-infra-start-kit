"""Customer model."""

from datetime import datetime, timezone
from uuid import uuid4

from beanie import Document, Indexed
from pydantic import ConfigDict, Field


class Customer(Document):
    """Customer — end user under a tenant."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    tenant_id: Indexed(str)
    plan_id: Indexed(str)
    external_id: str
    name: str | None = None
    email: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "customers"
        # Compound unique (tenant_id, external_id) enforced in application code
