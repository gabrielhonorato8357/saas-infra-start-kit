"""Ingestion service — validate, idempotency check, enqueue usage events."""

import json
from datetime import datetime
from decimal import Decimal

from models.customer import Customer
from models.meter import Meter
from models.usage_event import UsageEvent
from services.audit_service import (
    log_ingestion_accepted,
    log_ingestion_duplicate,
    log_ingestion_rejected,
)

STREAM_USAGE_EVENTS = "meterstack:usage_events"


async def ingest_events(
    tenant_id: str,
    events: list[dict],
    queue_push,
) -> tuple[int, int, list[dict]]:
    """Validate events, check idempotency, enqueue. Returns (accepted, rejected, errors).

    Each event dict must have: event_id, customer_id, meter_name, quantity, timestamp.
    """
    accepted = 0
    rejected = 0
    errors: list[dict] = []

    for ev in events:
        event_id = ev.get("event_id")
        customer_id = ev.get("customer_id")
        meter_name = ev.get("meter_name")
        quantity = ev.get("quantity")
        provider = ev.get("provider") or (ev.get("metadata") or {}).get("provider")
        model = ev.get("model") or (ev.get("metadata") or {}).get("model")
        timestamp = ev.get("timestamp")
        metadata = ev.get("metadata") or {}

        if not all([event_id, customer_id, meter_name, quantity is not None, timestamp]):
            rejected += 1
            errors.append({"event_id": event_id or "?", "reason": "invalid_payload"})
            await log_ingestion_rejected(tenant_id, event_id, "invalid_payload", ev)
            continue

        try:
            qty = Decimal(str(quantity))
            if qty <= 0:
                rejected += 1
                errors.append({"event_id": event_id, "reason": "invalid_quantity"})
                await log_ingestion_rejected(tenant_id, event_id, "invalid_quantity", ev)
                continue
        except Exception:
            rejected += 1
            errors.append({"event_id": event_id, "reason": "invalid_quantity"})
            await log_ingestion_rejected(tenant_id, event_id, "invalid_quantity", ev)
            continue

        try:
            ts = (
                datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                if isinstance(timestamp, str)
                else timestamp
            )
        except Exception:
            rejected += 1
            errors.append({"event_id": event_id, "reason": "invalid_timestamp"})
            await log_ingestion_rejected(tenant_id, event_id, "invalid_timestamp", ev)
            continue

        # Idempotency: if already recorded or pending, accept without enqueue (no double-count)
        existing = await UsageEvent.find_one(
            UsageEvent.tenant_id == tenant_id,
            UsageEvent.event_id == event_id,
        )
        if existing:
            await log_ingestion_duplicate(tenant_id, event_id)
            accepted += 1
            continue

        # Validate customer exists (tenant-scoped)
        customer = await Customer.find_one(
            Customer.id == customer_id,
            Customer.tenant_id == tenant_id,
        )
        if not customer:
            rejected += 1
            errors.append({"event_id": event_id, "reason": "unknown_customer"})
            await log_ingestion_rejected(tenant_id, event_id, "unknown_customer", ev)
            continue

        # Validate meter exists (tenant-scoped)
        meter = await Meter.find_one(
            Meter.tenant_id == tenant_id,
            Meter.name == meter_name,
        )
        if not meter:
            rejected += 1
            errors.append({"event_id": event_id, "reason": "unknown_meter"})
            await log_ingestion_rejected(tenant_id, event_id, "unknown_meter", ev)
            continue

        # Enqueue for worker
        try:
            payload = {
                "tenant_id": tenant_id,
                "customer_id": customer_id,
                "meter_name": meter_name,
                "quantity": str(qty),
                "event_id": event_id,
                "timestamp": ts.isoformat(),
                "metadata": json.dumps(metadata) if metadata else "{}",
            }
            if provider:
                payload["provider"] = str(provider)
            if model:
                payload["model"] = str(model)
            await queue_push(STREAM_USAGE_EVENTS, payload)
            await log_ingestion_accepted(
                tenant_id, event_id, customer_id, meter_name, str(qty)
            )
            accepted += 1
        except Exception:
            rejected += 1
            errors.append({"event_id": event_id, "reason": "enqueue_failed"})
            await log_ingestion_rejected(tenant_id, event_id, "enqueue_failed", ev)

    return accepted, rejected, errors
