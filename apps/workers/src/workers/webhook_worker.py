"""Webhook delivery worker — consume from Redis stream, POST to endpoints with HMAC signature."""

import asyncio
import hashlib
import hmac
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Ensure api models are importable (monorepo)
_api_src = Path(__file__).resolve().parent.parent.parent.parent / "api" / "src"
if _api_src.exists():
    sys.path.insert(0, str(_api_src))

import httpx
from beanie import init_beanie
from pymongo import AsyncMongoClient

from models.alert import Alert
from models.webhook_endpoint import WebhookEndpoint

STREAM = "meterstack:webhook_events"
BATCH_SIZE = 100
BLOCK_MS = 5000
TIMEOUT_S = 30
MAX_RETRIES = 3
RETRY_BASE_DELAY = 1


def _compute_signature(secret: str, body: bytes, timestamp: str) -> str:
    """Compute HMAC-SHA256 signature per contracts/webhooks.md.

    Sign raw_body; include timestamp in header for optional replay prevention.
    """
    sig = hmac.new(
        secret.encode("utf-8"),
        body,
        hashlib.sha256,
    ).hexdigest()
    return f"t={timestamp},v1={sig}"


async def _deliver_webhook(
    url: str,
    secret: str,
    event_id: str,
    event_type: str,
    tenant_id: str,
    data: dict,
) -> bool:
    """POST to webhook URL with signature. Returns True on success."""
    payload = {
        "id": event_id,
        "type": event_type,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tenant_id": tenant_id,
        "data": data,
    }
    body = json.dumps(payload).encode("utf-8")
    ts = str(int(time.time()))
    signature = _compute_signature(secret, body, ts)

    for attempt in range(MAX_RETRIES):
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT_S) as client:
                r = await client.post(
                    url,
                    content=body,
                    headers={
                        "Content-Type": "application/json",
                        "X-MeterStack-Signature": signature,
                    },
                )
            if 200 <= r.status_code < 300:
                return True
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                delay = RETRY_BASE_DELAY * (2**attempt)
                await asyncio.sleep(delay)
            else:
                print(f"Webhook delivery failed after {MAX_RETRIES} attempts: {e}")
                return False
    return False


async def process_webhook_event(msg_id: str, data: dict) -> bool:
    """Process single webhook event. Returns True if processed successfully."""
    tenant_id = data.get("tenant_id")
    event_type = data.get("event_type")
    payload_str = data.get("payload")
    alert_id = data.get("alert_id")

    if not tenant_id or not event_type or not payload_str:
        return True  # Ack invalid messages to avoid blocking

    try:
        payload_data = json.loads(payload_str)
    except json.JSONDecodeError:
        return True

    endpoints = await WebhookEndpoint.find(
        {"tenant_id": tenant_id, "events": event_type}
    ).to_list()

    if not endpoints:
        return True  # No endpoints, nothing to deliver

    from uuid import uuid4

    event_id = f"evt_webhook_{uuid4().hex[:16]}"

    all_ok = True
    for ep in endpoints:
        ok = await _deliver_webhook(
            ep.url,
            ep.secret,
            event_id,
            event_type,
            tenant_id,
            payload_data,
        )
        if not ok:
            all_ok = False

    if all_ok and alert_id:
        alert = await Alert.find_one(Alert.id == alert_id)
        if alert:
            alert.delivered_at = datetime.now(timezone.utc)
            await alert.save()

    return all_ok


async def run_webhook_worker():
    """Main worker loop: XREAD from webhook stream, deliver, ack."""
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/meterstack")
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    from urllib.parse import urlparse

    client = AsyncMongoClient(mongo_uri)
    parsed = urlparse(mongo_uri)
    db_name = (parsed.path or "/meterstack").strip("/") or "meterstack"
    # Use client[db_name] — do NOT use get_default_database() or client[...]; AsyncDatabase has no bool()
    db = client[db_name]
    await init_beanie(
        database=db,
        document_models=[WebhookEndpoint, Alert],
    )

    import redis.asyncio as redis

    r = redis.from_url(redis_url, decode_responses=True)
    last_id = "0"

    while True:
        try:
            result = await r.xread({STREAM: last_id}, count=BATCH_SIZE, block=BLOCK_MS)
            if not result:
                continue
            for stream_name, messages in result:
                for msg_id, fields in messages:
                    last_id = msg_id
                    data = dict(zip(fields[::2], fields[1::2]))
                    success = await process_webhook_event(msg_id, data)
                    if success:
                        await r.xdel(STREAM, msg_id)
        except Exception as e:
            print(f"Webhook worker error: {e}")
            await asyncio.sleep(5)


if __name__ == "__main__":
    import asyncio

    asyncio.run(run_webhook_worker())
