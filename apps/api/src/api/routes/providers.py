"""Providers routes — GET /v1/providers (list available provider pricing)."""

from fastapi import APIRouter

from config.provider_pricing_loader import load_provider_pricing

router = APIRouter(prefix="/providers", tags=["providers"])


@router.get("")
async def list_providers():
    """List providers with built-in pricing. No auth required."""
    pricing = load_provider_pricing()
    return {
        "providers": list(pricing.keys()),
        "description": "Plans can set provider to use built-in pricing. Events should include provider and model.",
    }
