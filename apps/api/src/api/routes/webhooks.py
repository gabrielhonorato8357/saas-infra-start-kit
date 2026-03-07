"""Webhook routes — CRUD for tenant webhook endpoints."""

import secrets
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from api.errors import APIError
from api.middleware.auth import get_api_key, get_tenant_context
from models.tenant import Tenant
from models.webhook_endpoint import WebhookEndpoint

router = APIRouter(prefix="/tenants/{tenant_id}/webhooks", tags=["webhooks"])

WEBHOOK_EVENTS = ["usage_threshold", "limit_exceeded", "invoice_generated"]


class WebhookCreate(BaseModel):
    """Create webhook request per contracts/rest-api.md."""

    url: str
    events: list[str] = Field(default_factory=lambda: ["usage_threshold", "limit_exceeded"])


class WebhookUpdate(BaseModel):
    """PATCH webhook request."""

    url: str | None = None
    events: list[str] | None = None


class WebhookResponse(BaseModel):
    """Webhook response (secret only on create)."""

    id: str
    url: str
    events: list[str]
    created_at: str
    secret: str | None = None  # Only populated on create — store securely


async def _verify_tenant(tenant_id: str, context: dict) -> None:
    """Verify tenant exists and caller can access it (operator or tenant scope match)."""
    if not context.get("is_operator") and context.get("tenant_id") != tenant_id:
        raise APIError(status_code=403, code="forbidden", message="Tenant scope mismatch")
    tenant = await Tenant.find_one(Tenant.id == tenant_id)
    if not tenant:
        raise APIError(status_code=404, code="not_found", message="Tenant not found")


def _validate_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise APIError(
            status_code=400,
            code="invalid_url",
            message="Webhook URL must use HTTPS",
        )
    if not parsed.netloc:
        raise APIError(
            status_code=400,
            code="invalid_url",
            message="Webhook URL must be valid",
        )


def _validate_events(events: list[str]) -> None:
    invalid = [e for e in events if e not in WEBHOOK_EVENTS]
    if invalid:
        raise APIError(
            status_code=400,
            code="invalid_events",
            message=f"Invalid event types: {invalid}. Valid: {WEBHOOK_EVENTS}",
        )


@router.post("", response_model=WebhookResponse, status_code=status.HTTP_201_CREATED)
async def create_webhook(
    tenant_id: str,
    body: WebhookCreate,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Create webhook endpoint for tenant. Secret is generated server-side."""
    await _verify_tenant(tenant_id, context)
    _validate_url(body.url)
    _validate_events(body.events)

    secret = secrets.token_urlsafe(32)
    webhook = WebhookEndpoint(
        tenant_id=tenant_id,
        url=body.url,
        events=body.events,
        secret=secret,
    )
    await webhook.insert()

    return WebhookResponse(
        id=webhook.id,
        url=webhook.url,
        events=webhook.events,
        created_at=webhook.created_at.isoformat(),
        secret=secret,
    )


@router.get("", response_model=list[WebhookResponse])
async def list_webhooks(
    tenant_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """List webhook endpoints for tenant."""
    await _verify_tenant(tenant_id, context)
    endpoints = await WebhookEndpoint.find(WebhookEndpoint.tenant_id == tenant_id).to_list()
    return [
        WebhookResponse(
            id=ep.id,
            url=ep.url,
            events=ep.events,
            created_at=ep.created_at.isoformat(),
        )
        for ep in endpoints
    ]


@router.get("/{webhook_id}", response_model=WebhookResponse)
async def get_webhook(
    tenant_id: str,
    webhook_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Get webhook endpoint by ID."""
    await _verify_tenant(tenant_id, context)
    ep = await WebhookEndpoint.find_one(
        WebhookEndpoint.id == webhook_id,
        WebhookEndpoint.tenant_id == tenant_id,
    )
    if not ep:
        raise APIError(status_code=404, code="not_found", message="Webhook not found")
    return WebhookResponse(
        id=ep.id,
        url=ep.url,
        events=ep.events,
        created_at=ep.created_at.isoformat(),
    )


@router.patch("/{webhook_id}", response_model=WebhookResponse)
async def update_webhook(
    tenant_id: str,
    webhook_id: str,
    body: WebhookUpdate,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Update webhook endpoint."""
    await _verify_tenant(tenant_id, context)
    ep = await WebhookEndpoint.find_one(
        WebhookEndpoint.id == webhook_id,
        WebhookEndpoint.tenant_id == tenant_id,
    )
    if not ep:
        raise APIError(status_code=404, code="not_found", message="Webhook not found")

    if body.url is not None:
        _validate_url(body.url)
        ep.url = body.url
    if body.events is not None:
        _validate_events(body.events)
        ep.events = body.events

    await ep.save()
    return WebhookResponse(
        id=ep.id,
        url=ep.url,
        events=ep.events,
        created_at=ep.created_at.isoformat(),
    )


@router.delete("/{webhook_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_webhook(
    tenant_id: str,
    webhook_id: str,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Delete webhook endpoint."""
    await _verify_tenant(tenant_id, context)
    ep = await WebhookEndpoint.find_one(
        WebhookEndpoint.id == webhook_id,
        WebhookEndpoint.tenant_id == tenant_id,
    )
    if not ep:
        raise APIError(status_code=404, code="not_found", message="Webhook not found")
    await ep.delete()
