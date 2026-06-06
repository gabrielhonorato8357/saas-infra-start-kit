"""Role model."""

from datetime import UTC, datetime
from uuid import uuid4

from beanie import Document, Indexed
from pydantic import ConfigDict, Field


class Role(Document):
    """Organization role with explicit permission strings."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    organization_id: Indexed(str)
    name: str
    description: str | None = None
    permissions: list[str] = Field(default_factory=list)
    is_system: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Settings:
        name = "roles"
