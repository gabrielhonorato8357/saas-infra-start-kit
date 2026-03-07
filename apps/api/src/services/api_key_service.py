"""API key rotation: create, list, revoke (FR-032a)."""

import hashlib
import secrets
from datetime import datetime, timezone
from uuid import uuid4

from models.api_key import APIKey


def hash_key(plain: str) -> str:
    """Hash API key for storage."""
    return hashlib.sha256(plain.encode()).hexdigest()


def generate_key() -> str:
    """Generate a new API key (shown only once)."""
    return f"tt_{secrets.token_urlsafe(32)}"


async def create_api_key(
    tenant_id: str,
    name: str | None = None,
) -> tuple[str, APIKey]:
    """Create new API key. Returns (plain_key, api_key_model). Plain key shown only once."""
    plain = generate_key()
    key_hash = hash_key(plain)
    api_key = APIKey(
        id=str(uuid4()),
        tenant_id=tenant_id,
        key_hash=key_hash,
        name=name,
    )
    await api_key.insert()
    return plain, api_key


async def list_api_keys(tenant_id: str) -> list[APIKey]:
    """List API keys for tenant."""
    return await APIKey.find(APIKey.tenant_id == tenant_id).sort(APIKey.created_at).to_list()


async def revoke_api_key(tenant_id: str, key_id: str) -> bool:
    """Revoke (delete) API key. Returns True if found and deleted."""
    key = await APIKey.find_one(
        APIKey.id == key_id,
        APIKey.tenant_id == tenant_id,
    )
    if key:
        await key.delete()
        return True
    return False


async def lookup_by_hash(key_hash: str) -> APIKey | None:
    """Look up API key by hash. Returns APIKey if found and not expired."""
    key = await APIKey.find_one(APIKey.key_hash == key_hash)
    if key and (
        key.expires_at is None or key.expires_at > datetime.now(timezone.utc)
    ):
        return key
    return None
