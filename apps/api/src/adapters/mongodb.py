"""MongoDB database adapter implementation."""

import os

from beanie import init_beanie
from pymongo import ASCENDING, AsyncMongoClient
from pymongo.errors import OperationFailure

from models.alert import Alert
from models.api_key import APIKey
from models.audit_log import AuditLog
from models.budget import Budget
from models.customer import Customer
from models.invoice import Invoice
from models.membership import Membership
from models.meter import Meter
from models.organization import Organization
from models.plan import Plan
from models.role import Role
from models.tenant import Tenant
from models.usage_event import UsageEvent
from models.user import User
from models.wallet import Wallet
from models.webhook_endpoint import WebhookEndpoint

DOCUMENT_MODELS = [
    Tenant,
    Organization,
    User,
    Role,
    Membership,
    APIKey,
    Meter,
    Plan,
    Customer,
    Wallet,
    Budget,
    WebhookEndpoint,
    Alert,
    UsageEvent,
    AuditLog,
    Invoice,
]


class MongoDBAdapter:
    """MongoDB implementation using Beanie ODM."""

    def __init__(self, uri: str, db_name: str = "meterstack"):
        self._uri = uri
        self._db_name = db_name
        self._client: AsyncMongoClient | None = None

    async def init(self) -> None:
        """Initialize Beanie with PyMongo async client."""
        timeout_ms = int(os.getenv("MONGODB_SERVER_SELECTION_TIMEOUT_MS", "5000"))
        self._client = AsyncMongoClient(self._uri, serverSelectionTimeoutMS=timeout_ms)
        database = self._client[self._db_name]
        await init_beanie(database=database, document_models=DOCUMENT_MODELS)
        # Create compound unique index for customers (avoids Beanie index parsing issues)
        try:
            await database["customers"].create_index(
                [("tenant_id", ASCENDING), ("external_id", ASCENDING)],
                unique=True,
                name="uq_customers_tenant_external_id",
            )
        except OperationFailure as e:
            if e.code != 85 and "already exists" not in str(e).lower():
                raise
        try:
            await database["usage_events"].create_index(
                [("tenant_id", ASCENDING), ("event_id", ASCENDING)],
                unique=True,
                name="uq_usage_events_tenant_event_id",
            )
        except OperationFailure as e:
            if e.code != 85 and "already exists" not in str(e).lower():
                raise
        try:
            await database["organizations"].create_index(
                [("slug", ASCENDING)],
                unique=True,
                name="uq_organizations_slug",
            )
        except OperationFailure as e:
            if e.code != 85 and "already exists" not in str(e).lower():
                raise
        try:
            await database["roles"].create_index(
                [("organization_id", ASCENDING), ("name", ASCENDING)],
                unique=True,
                name="uq_roles_organization_name",
            )
        except OperationFailure as e:
            if e.code != 85 and "already exists" not in str(e).lower():
                raise
        try:
            await database["memberships"].create_index(
                [("organization_id", ASCENDING), ("user_id", ASCENDING)],
                unique=True,
                name="uq_memberships_organization_user",
            )
        except OperationFailure as e:
            if e.code != 85 and "already exists" not in str(e).lower():
                raise
        try:
            await database["users"].create_index(
                [("email", ASCENDING)],
                unique=True,
                name="uq_users_email",
            )
        except OperationFailure as e:
            if e.code != 85 and "already exists" not in str(e).lower():
                raise

    async def health_check(self) -> bool:
        """Check database connectivity."""
        try:
            if self._client:
                await self._client.admin.command("ping")
            return True
        except Exception:
            return False
