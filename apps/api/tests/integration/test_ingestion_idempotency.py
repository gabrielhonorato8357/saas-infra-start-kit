"""Integration test: verify no double-counting when duplicate event_id sent (T027)."""

from datetime import datetime, timezone

import pytest


@pytest.mark.integration
async def test_duplicate_event_id_no_double_count(client, drain_queue):
    """Send same event_id twice; usage must not be double-counted."""
    # 1. Create tenant (bootstrap)
    r = await client.post(
        "/v1/tenants",
        json={"name": "Idempotency Test", "slug": f"idem-{datetime.now(timezone.utc).timestamp()}"},
    )
    assert r.status_code == 201
    tenant_id = r.json()["id"]

    # 2. Create API key
    r = await client.post(f"/v1/tenants/{tenant_id}/api-keys", json={"name": "test"})
    assert r.status_code == 201
    api_key = r.json()["key"]

    headers = {"x-api-key": api_key}

    # 3. Get plan and create customer
    r = await client.get(f"/v1/tenants/{tenant_id}/plans", headers=headers)
    assert r.status_code == 200
    plans = r.json()
    assert len(plans) >= 1
    plan_id = plans[0]["id"]

    r = await client.post(
        f"/v1/tenants/{tenant_id}/customers",
        headers=headers,
        json={"external_id": "user_1", "plan_id": plan_id},
    )
    assert r.status_code == 201
    customer_id = r.json()["id"]

    # 4. Ingest event (first time)
    event_id = "evt_idem_001"
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = await client.post(
        "/v1/events",
        headers=headers,
        json={
            "event_id": event_id,
            "customer_id": customer_id,
            "meter_name": "token_count",
            "quantity": 1000,
            "timestamp": ts,
        },
    )
    assert r.status_code == 202
    assert r.json()["accepted"] == 1
    assert r.json()["rejected"] == 0

    # 5. Drain queue (process first event)
    processed = await drain_queue()
    assert processed >= 1

    # 6. Send SAME event_id again (duplicate)
    r = await client.post(
        "/v1/events",
        headers=headers,
        json={
            "event_id": event_id,
            "customer_id": customer_id,
            "meter_name": "token_count",
            "quantity": 999,  # Different quantity - should be ignored
            "timestamp": ts,
        },
    )
    assert r.status_code == 202
    assert r.json()["accepted"] == 1  # API accepts (idempotent)
    assert r.json()["rejected"] == 0

    # 7. Drain queue (duplicate should be skipped, not double-counted)
    await drain_queue()

    # 8. Get balance — usage must be 1000, NOT 1000+999
    r = await client.get(
        f"/v1/tenants/{tenant_id}/customers/{customer_id}/balance",
        headers=headers,
    )
    assert r.status_code == 200
    usage = r.json()["usage"]
    assert "token_count" in usage
    token_usage = usage["token_count"]
    # Can be dict with "default" key or float
    if isinstance(token_usage, dict):
        token_usage = float(token_usage.get("default", 0))
    assert token_usage == 1000.0, f"Expected 1000, got {token_usage} (double-count)"
