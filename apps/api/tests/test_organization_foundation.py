"""Organization foundation tests that do not require external services."""

from uuid import UUID

from main import app
from models.membership import Membership
from models.organization import Organization
from models.role import Role
from models.user import User


def test_organization_models_use_uuid_string_ids():
    """Organization-layer documents should default to UUID string primary keys."""
    for model in [Organization, User, Role, Membership]:
        generated_id = model.model_fields["id"].default_factory()
        assert str(UUID(generated_id)) == generated_id

    assert Organization.Settings.name == "organizations"
    assert User.model_fields["is_active"].default is True
    assert Role.model_fields["permissions"].default_factory() == []
    assert Membership.Settings.name == "memberships"


def test_organization_routes_are_registered():
    """Organization create/list/detail endpoints should be mounted under /v1."""
    paths = {route.path for route in app.routes}

    assert "/v1/organizations" in paths
    assert "/v1/organizations/{organization_id}" in paths
