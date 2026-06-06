"""Organization model."""

from datetime import UTC, datetime
from uuid import uuid4

from beanie import Document, Indexed
from pydantic import ConfigDict, Field


class Organization(Document):
    """Organization — customer account/workspace that owns billing resources."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    tenant_id: Indexed(str)
    name: str
    slug: Indexed(str)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Settings:
        name = "organizations"
