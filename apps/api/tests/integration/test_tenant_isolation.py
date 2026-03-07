"""Integration test: verify cross-tenant isolation for usage events (T028)."""

from datetime import datetime, timezone

import pytest


@pytest.mark.integration
async def test_tenant_isolation_balance(client):
    """Tenant A cannot access Tenant B's customer balance."""
    # 1. Create two tenants
    ts = datetime.now(timezone.utc).timestamp()
    r = await client.post(
        "/v1/tenants",
        json={"name": "Tenant A", "slug": f"tenant-a-{ts}"},
    )
    assert r.status_code == 201
    tenant_a_id = r.json()["id"]

    r = await client.post(
        "/v1/tenants",
        json={"name": "Tenant B", "slug": f"tenant-b-{ts}"},
    )
    assert r.status_code == 201
    tenant_b_id = r.json()["id"]

    # 2. Create API key for Tenant A only
    r = await client.post(
        f"/v1/tenants/{tenant_a_id}/api-keys",
        json={"name": "tenant-a-key"},
    )
    assert r.status_code == 201
    key_a = r.json()["key"]

    headers_a = {"x-api-key": key_a}

    # 3. Create customer for Tenant A
    r = await client.get(f"/v1/tenants/{tenant_a_id}/plans", headers=headers_a)
    assert r.status_code == 200
    plan_id = r.json()[0]["id"]

    r = await client.post(
        f"/v1/tenants/{tenant_a_id}/customers",
        headers=headers_a,
        json={"external_id": "cust_a", "plan_id": plan_id},
    )
    assert r.status_code == 201
    # Customer A created (id not needed for this test)

    # 4. Create customer for Tenant B (need API key for B)
    r = await client.post(
        f"/v1/tenants/{tenant_b_id}/api-keys",
        json={"name": "tenant-b-key"},
    )
    assert r.status_code == 201
    key_b = r.json()["key"]
    headers_b = {"x-api-key": key_b}

    r = await client.get(f"/v1/tenants/{tenant_b_id}/plans", headers=headers_b)
    assert r.status_code == 200
    plan_b_id = r.json()[0]["id"]

    r = await client.post(
        f"/v1/tenants/{tenant_b_id}/customers",
        headers=headers_b,
        json={"external_id": "cust_b", "plan_id": plan_b_id},
    )
    assert r.status_code == 201
    customer_b_id = r.json()["id"]

    # 5. Tenant A tries to get Tenant B's customer balance -> 403
    r = await client.get(
        f"/v1/tenants/{tenant_b_id}/customers/{customer_b_id}/balance",
        headers=headers_a,
    )
    assert r.status_code == 403


@pytest.mark.integration
async def test_tenant_isolation_event_rejected_unknown_customer(client):
    """Tenant A cannot record usage for Tenant B's customer."""
    ts = datetime.now(timezone.utc).timestamp()
    # Create Tenant A and B with customers
    r = await client.post(
        "/v1/tenants",
        json={"name": "Tenant A", "slug": f"iso-a-{ts}"},
    )
    assert r.status_code == 201
    tenant_a_id = r.json()["id"]

    r = await client.post(
        "/v1/tenants",
        json={"name": "Tenant B", "slug": f"iso-b-{ts}"},
    )
    assert r.status_code == 201
    tenant_b_id = r.json()["id"]

    # API key for A
    r = await client.post(
        f"/v1/tenants/{tenant_a_id}/api-keys",
        json={},
    )
    key_a = r.json()["key"]
    headers_a = {"x-api-key": key_a}

    # Customer for B (using B's key)
    r = await client.post(
        f"/v1/tenants/{tenant_b_id}/api-keys",
        json={},
    )
    key_b = r.json()["key"]
    headers_b = {"x-api-key": key_b}

    r = await client.get(f"/v1/tenants/{tenant_b_id}/plans", headers=headers_b)
    plan_b_id = r.json()[0]["id"]

    r = await client.post(
        f"/v1/tenants/{tenant_b_id}/customers",
        headers=headers_b,
        json={"external_id": "b_cust", "plan_id": plan_b_id},
    )
    customer_b_id = r.json()["id"]

    # Tenant A tries to emit event for Tenant B's customer
    # Request is scoped to tenant A (from API key), customer_b belongs to B
    # -> rejected as unknown_customer
    r = await client.post(
        "/v1/events",
        headers=headers_a,
        json={
            "event_id": "evt_cross_tenant",
            "customer_id": customer_b_id,
            "meter_name": "token_count",
            "quantity": 100,
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    )
    assert r.status_code == 202
    assert r.json()["accepted"] == 0
    assert r.json()["rejected"] == 1
    assert any(e["reason"] == "unknown_customer" for e in r.json()["errors"])
