"""Organization service — workspace layer over tenant-scoped billing resources."""

from models.membership import Membership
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


async def create_organization(
    name: str,
    slug: str,
    owner_user_id: str | None = None,
) -> Organization:
    """Create an organization and matching tenant-backed billing workspace."""
    tenant = await create_tenant(name=name, slug=slug)
    organization = Organization(id=tenant.id, tenant_id=tenant.id, name=name, slug=slug)
    await organization.insert()
    roles = await _seed_default_roles(organization.id)
    if owner_user_id:
        await Membership(
            organization_id=organization.id,
            user_id=owner_user_id,
            role_id=roles["owner"].id,
        ).insert()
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
    user_id: str | None = None,
) -> list[Organization]:
    """List organizations visible to caller."""
    if is_operator:
        return await Organization.find().to_list()
    if user_id:
        memberships = await Membership.find(Membership.user_id == user_id).to_list()
        organization_ids = [membership.organization_id for membership in memberships]
        if not organization_ids:
            return []
        return await Organization.find({"_id": {"$in": organization_ids}}).to_list()
    if not tenant_id:
        return []
    organization = await Organization.find_one(Organization.tenant_id == tenant_id)
    return [organization] if organization else []


async def tenant_slug_exists(slug: str) -> bool:
    """Return true when a legacy tenant already uses this slug."""
    return bool(await Tenant.find_one(Tenant.slug == slug))


async def user_has_permission(user_id: str, organization_id: str, permission: str) -> bool:
    """Return true when a user's membership role grants permission."""
    membership = await Membership.find_one(
        Membership.organization_id == organization_id,
        Membership.user_id == user_id,
    )
    if not membership:
        return False
    role = await Role.find_one(Role.id == membership.role_id)
    if not role:
        return False
    return any(_permission_matches(grant, permission) for grant in role.permissions)


async def _seed_default_roles(organization_id: str) -> dict[str, Role]:
    """Create default organization roles."""
    roles: dict[str, Role] = {}
    for role_data in DEFAULT_ROLES:
        role = Role(
            organization_id=organization_id,
            name=role_data["name"],
            description=role_data["description"],
            permissions=role_data["permissions"],
            is_system=True,
        )
        await role.insert()
        roles[role.name] = role
    return roles


def _permission_matches(grant: str, permission: str) -> bool:
    """Match exact permissions and prefix wildcards such as organization:*."""
    if grant == permission or grant == "*":
        return True
    if grant.endswith("*"):
        return permission.startswith(grant[:-1])
    return False
