"""Organization routes — POST/GET /v1/organizations."""

import os

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from api.errors import APIError
from api.middleware.auth import get_auth_context, get_optional_auth_context
from services.organization_service import (
    create_organization as create_organization_svc,
)
from services.organization_service import (
    get_organization as get_organization_svc,
)
from services.organization_service import (
    get_organization_by_slug,
    list_organizations_for_context,
    tenant_slug_exists,
    user_has_permission,
)

router = APIRouter(prefix="/organizations", tags=["organizations"])


class OrganizationCreate(BaseModel):
    """Create organization request."""

    name: str
    slug: str


class OrganizationResponse(BaseModel):
    """Organization response."""

    id: str
    tenant_id: str
    name: str
    slug: str


async def _require_organization_read(context: dict, organization_id: str, tenant_id: str) -> None:
    """Raise 403 if context cannot access the organization."""
    if context.get("is_operator"):
        return
    if context.get("user_id"):
        if await user_has_permission(context["user_id"], organization_id, "organization:read"):
            return
        raise APIError(status_code=403, code="forbidden", message="Organization access denied")
    if context.get("tenant_id") != tenant_id:
        raise APIError(status_code=403, code="forbidden", message="Organization scope mismatch")


@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
async def create_organization(
    body: OrganizationCreate,
    context: dict | None = Depends(get_optional_auth_context),
):
    """Create organization. Registered users become owners; operators can bootstrap."""
    if os.getenv("OPERATOR_API_KEY"):
        if not context or (not context.get("is_operator") and not context.get("user_id")):
            raise APIError(status_code=403, code="forbidden", message="Authentication required")

    if await get_organization_by_slug(body.slug) or await tenant_slug_exists(body.slug):
        raise APIError(status_code=409, code="conflict", message="Organization slug already exists")

    owner_user_id = context.get("user_id") if context else None
    organization = await create_organization_svc(
        name=body.name,
        slug=body.slug,
        owner_user_id=owner_user_id,
    )
    return OrganizationResponse(
        id=organization.id,
        tenant_id=organization.tenant_id,
        name=organization.name,
        slug=organization.slug,
    )


@router.get("", response_model=list[OrganizationResponse])
async def list_organizations(
    context: dict = Depends(get_auth_context),
):
    """List organizations visible to caller."""
    organizations = await list_organizations_for_context(
        tenant_id=context.get("tenant_id"),
        is_operator=context.get("is_operator", False),
        user_id=context.get("user_id"),
    )
    return [
        OrganizationResponse(
            id=org.id,
            tenant_id=org.tenant_id,
            name=org.name,
            slug=org.slug,
        )
        for org in organizations
    ]


@router.get("/{organization_id}", response_model=OrganizationResponse)
async def get_organization(
    organization_id: str,
    context: dict = Depends(get_auth_context),
):
    """Get organization by id. Operator or organization scope match."""
    organization = await get_organization_svc(organization_id)
    if not organization:
        raise APIError(status_code=404, code="not_found", message="Organization not found")
    await _require_organization_read(context, organization.id, organization.tenant_id)
    return OrganizationResponse(
        id=organization.id,
        tenant_id=organization.tenant_id,
        name=organization.name,
        slug=organization.slug,
    )
