"""AuditLog model — audit trail for billing-critical operations (FR-005)."""

from datetime import datetime, timezone
from uuid import uuid4

from beanie import Document, Indexed
from pydantic import ConfigDict, Field


class AuditLog(Document):
    """Audit log entry for ingestion, plan application, invoice generation."""

    model_config = ConfigDict(populate_by_name=True)
    id: str = Field(default_factory=lambda: str(uuid4()), alias="_id")
    tenant_id: Indexed(str)
    operation: str
    entity_type: str
    entity_id: str | None = None
    reason: str | None = None
    payload: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "audit_logs"
        indexes = [
            [("tenant_id", 1), ("created_at", -1)],
        ]
