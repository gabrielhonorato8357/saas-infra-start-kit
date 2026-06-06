"""User model."""

from datetime import UTC, datetime
from uuid import uuid4

from beanie import Document, Indexed
from pydantic import ConfigDict, Field


class User(Document):
    """User account for dashboard and organization membership."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    email: Indexed(str)
    name: str | None = None
    password_hash: str | None = None
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Settings:
        name = "users"
