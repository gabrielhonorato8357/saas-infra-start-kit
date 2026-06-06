"""
MeterStack Python SDK — emit usage, get balance, check entitlements.
FR-025, FR-026, FR-027: 3-line emit, sensible defaults.
"""

import os
import random
import string
from typing import Any

import httpx


class MeterStack:
    """Client for MeterStack usage-based billing API."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        tenant_id: str | None = None,
    ):
        self.api_key = api_key or os.environ.get("METERSTACK_API_KEY") or ""
        self.base_url = (base_url or os.environ.get("METERSTACK_BASE_URL") or "http://localhost:8000").rstrip("/")
        self.tenant_id = tenant_id or os.environ.get("METERSTACK_TENANT_ID")

    def emit(
        self,
        customer_id: str,
        meter_name: str,
        quantity: float,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, int]:
        """
        Emit a usage event. Idempotent via generated event_id.

        Example:
            client = MeterStack(api_key=os.environ["METERSTACK_API_KEY"])
            client.emit("cust_xxx", "token_count", 1500)
        """
        from datetime import datetime, timezone

        event_id = f"evt_{datetime.now(timezone.utc).timestamp():.0f}_{''.join(random.choices(string.ascii_lowercase + string.digits, k=9))}"
        timestamp = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        body = {
            "event_id": event_id,
            "customer_id": customer_id,
            "meter_name": meter_name,
            "quantity": quantity,
            "timestamp": timestamp,
        }
        if metadata:
            body["metadata"] = metadata

        with httpx.Client() as client:
            r = client.post(
                f"{self.base_url}/v1/events",
                json=body,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}",
                },
            )
        r.raise_for_status()
        data = r.json()
        return {"accepted": data["accepted"], "rejected": data["rejected"]}

    def get_balance(self, customer_id: str, tenant_id: str | None = None) -> dict[str, Any]:
        """
        Get customer balance (credits, usage per meter, billing cycle).
        tenant_id from config or pass as second arg.
        """
        tid = tenant_id or self.tenant_id
        if not tid:
            raise ValueError("tenant_id required (set in config or pass as second arg)")
        with httpx.Client() as client:
            r = client.get(
                f"{self.base_url}/v1/tenants/{tid}/customers/{customer_id}/balance",
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
        r.raise_for_status()
        return r.json()

    def check_entitlement(
        self,
        customer_id: str,
        meter_name: str,
        quantity: float,
        tenant_id: str | None = None,
    ) -> dict[str, Any]:
        """
        Check if customer can consume quantity on meter (hard limit).
        tenant_id from config or pass as fourth arg.
        """
        tid = tenant_id or self.tenant_id
        if not tid:
            raise ValueError("tenant_id required (set in config or pass as fourth arg)")
        with httpx.Client() as client:
            r = client.post(
                f"{self.base_url}/v1/tenants/{tid}/customers/{customer_id}/check-entitlement",
                json={"meter_name": meter_name, "quantity": quantity},
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}",
                },
            )
        r.raise_for_status()
        return r.json()
