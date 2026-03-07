"""WebhookEndpoint model — tenant webhook configuration (FR-033)."""

from datetime import datetime, timezone
from uuid import uuid4

from beanie import Document, Indexed
from pydantic import ConfigDict, Field


class WebhookEndpoint(Document):
    """WebhookEndpoint — tenant webhook URL and subscription."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    tenant_id: Indexed(str)
    url: str  # HTTPS URL
    events: list[str] = Field(default_factory=list)
    secret: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "webhook_endpoints"
