"""
Integration test: Python SDK against running API (T059).
Requires: Docker stack up, TOKENTOLL_API_KEY, TOKENTOLL_TENANT_ID, valid customer_id.
Run: pytest tests/integration/ -v
"""
import os

import pytest

from tokentoll import TokenToll

BASE_URL = os.environ.get("TOKENTOLL_BASE_URL", "http://localhost:8000")
API_KEY = os.environ.get("TOKENTOLL_API_KEY")
TENANT_ID = os.environ.get("TOKENTOLL_TENANT_ID")
CUSTOMER_ID = os.environ.get("TOKENTOLL_CUSTOMER_ID", "cust_test")


@pytest.fixture
def client():
    return TokenToll(
        api_key=API_KEY or "test-key",
        base_url=BASE_URL,
        tenant_id=TENANT_ID or None,
    )


def test_emit_sends_usage_event(client):
    """Emit usage event via SDK."""
    if not API_KEY:
        pytest.skip("TOKENTOLL_API_KEY not set")
    result = client.emit(CUSTOMER_ID, "token_count", 100)
    assert "accepted" in result
    assert "rejected" in result
    assert isinstance(result["accepted"], int)
    assert isinstance(result["rejected"], int)


def test_get_balance_returns_balance(client):
    """Get balance when tenant and customer exist."""
    if not API_KEY or not TENANT_ID:
        pytest.skip("TOKENTOLL_API_KEY and TOKENTOLL_TENANT_ID required")
    balance = client.get_balance(CUSTOMER_ID)
    assert "customer_id" in balance
    assert "usage" in balance
    assert "billing_cycle" in balance


def test_check_entitlement_returns_allowed(client):
    """Check entitlement returns allowed/remaining."""
    if not API_KEY or not TENANT_ID:
        pytest.skip("TOKENTOLL_API_KEY and TOKENTOLL_TENANT_ID required")
    result = client.check_entitlement(CUSTOMER_ID, "token_count", 1000)
    assert "allowed" in result
    assert isinstance(result["allowed"], bool)
