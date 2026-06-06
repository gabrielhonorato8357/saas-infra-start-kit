"""Membership model."""

from datetime import UTC, datetime
from uuid import uuid4

from beanie import Document, Indexed
from pydantic import ConfigDict, Field


class Membership(Document):
    """Join between a user, organization, and role."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    organization_id: Indexed(str)
    user_id: Indexed(str)
    role_id: Indexed(str)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Settings:
        name = "memberships"
