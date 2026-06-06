"""Organization service — workspace layer over tenant-scoped billing resources."""

from models.organization import Organization
from models.role import Role
from models.tenant import Tenant
from services.tenant_service import create_tenant

DEFAULT_ROLES = [
    {
        "name": "owner",
        "description": "Full organization administration",
        "permissions": ["organization:*", "billing:*", "members:*"],
    },
    {
        "name": "admin",
        "description": "Manage organization billing and configuration",
        "permissions": ["organization:read", "billing:*", "members:read"],
    },
    {
        "name": "member",
        "description": "Read organization resources",
        "permissions": ["organization:read", "billing:read"],
    },
]


async def create_organization(name: str, slug: str) -> Organization:
    """Create an organization and matching tenant-backed billing workspace."""
    tenant = await create_tenant(name=name, slug=slug)
    organization = Organization(id=tenant.id, tenant_id=tenant.id, name=name, slug=slug)
    await organization.insert()
    await _seed_default_roles(organization.id)
    return organization


async def get_organization(organization_id: str) -> Organization | None:
    """Get an organization by id."""
    return await Organization.find_one(Organization.id == organization_id)


async def get_organization_by_slug(slug: str) -> Organization | None:
    """Get an organization by slug."""
    return await Organization.find_one(Organization.slug == slug)


async def list_organizations_for_context(
    tenant_id: str | None,
    is_operator: bool = False,
) -> list[Organization]:
    """List organizations visible to caller."""
    if is_operator:
        return await Organization.find().to_list()
    if not tenant_id:
        return []
    organization = await Organization.find_one(Organization.tenant_id == tenant_id)
    return [organization] if organization else []


async def tenant_slug_exists(slug: str) -> bool:
    """Return true when a legacy tenant already uses this slug."""
    return bool(await Tenant.find_one(Tenant.slug == slug))


async def _seed_default_roles(organization_id: str) -> None:
    """Create default organization roles."""
    for role_data in DEFAULT_ROLES:
        role = Role(
            organization_id=organization_id,
            name=role_data["name"],
            description=role_data["description"],
            permissions=role_data["permissions"],
            is_system=True,
        )
        await role.insert()
