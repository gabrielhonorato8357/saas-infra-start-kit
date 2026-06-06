"""Ingestion worker — consume from Redis Streams, deduplicate, update Wallet."""

import asyncio
import json
import os
import sys
from datetime import datetime, timezone
from urllib.parse import urlparse
from decimal import Decimal
from pathlib import Path

# Ensure api models are importable (monorepo)
_api_src = Path(__file__).resolve().parent.parent.parent.parent / "api" / "src"
if _api_src.exists():
    sys.path.insert(0, str(_api_src))

from beanie import init_beanie
from pymongo import AsyncMongoClient

from models.alert import Alert, AlertType
from models.audit_log import AuditLog
from models.budget import Budget
from models.customer import Customer
from models.plan import Plan, PricingModel
from models.usage_event import UsageEvent, UsageEventStatus
from models.wallet import Wallet

from services.audit_service import (
    log_ingestion_budget_blocked,
    log_ingestion_duplicate,
    log_ingestion_hard_limit_blocked,
    log_ingestion_recorded,
)
from services.entitlement_service import (
    check_budget_cap,
    check_hard_limit,
    get_thresholds_to_fire,
)
from services.pricing_service import calculate_cost, calculate_cost_from_usage_balance

STREAM = "meterstack:usage_events"
WEBHOOK_STREAM = "meterstack:webhook_events"
BATCH_SIZE = 100
BLOCK_MS = 5000


async def _enqueue_webhook(
    redis_client, tenant_id: str, event_type: str, payload: dict, alert_id: str | None = None
) -> None:
    """Push webhook event to Redis stream for delivery worker."""
    try:
        data = {
            "tenant_id": tenant_id,
            "event_type": event_type,
            "payload": json.dumps(payload),
        }
        if alert_id:
            data["alert_id"] = alert_id
        await redis_client.xadd(WEBHOOK_STREAM, data)
    except Exception:
        pass  # Must not block ingestion


async def process_event(msg_id: str, data: dict, redis_client) -> None:
    """Process single usage event: idempotency check, insert, update wallet."""
    tenant_id = data.get("tenant_id")
    customer_id = data.get("customer_id")
    meter_name = data.get("meter_name")
    quantity = Decimal(data.get("quantity", "0"))
    provider = data.get("provider")
    model = data.get("model")
    event_id = data.get("event_id")
    timestamp = data.get("timestamp")
    metadata_raw = data.get("metadata", "{}")

    if not all([tenant_id, customer_id, meter_name, event_id]):
        return

    # Idempotency: skip if already recorded (return True to ack)
    existing = await UsageEvent.find_one(
        UsageEvent.tenant_id == tenant_id,
        UsageEvent.event_id == event_id,
    )
    if existing:
        await log_ingestion_duplicate(tenant_id, event_id)
        return

    # Entitlement checks: hard limit and budget cap block usage
    wallet = await Wallet.find_one(Wallet.customer_id == customer_id)
    if wallet:
        customer = await Customer.find_one(
            Customer.id == customer_id,
            Customer.tenant_id == tenant_id,
        )
        if customer:
            plan = await Plan.find_one(
                Plan.id == customer.plan_id,
                Plan.tenant_id == tenant_id,
            )
            usage = dict(wallet.usage_balance)
            meter_data = usage.get(meter_name)
            meter_total_before = Decimal("0")
            if isinstance(meter_data, dict):
                meter_total_before = sum(
                    Decimal(str(v)) for v in meter_data.values() if v
                )
            elif meter_data is not None and meter_data != "":
                meter_total_before = Decimal(str(meter_data))

            if plan:
                # Budget cap check (FR-017)
                budget = await Budget.find_one(Budget.customer_id == customer_id)
                if budget and budget.cap > 0:
                    current_cost = calculate_cost_from_usage_balance(
                        usage,
                        plan_provider=plan.provider,
                        plan_pricing_config=plan.pricing_config,
                        plan_pricing_model=plan.pricing_model.value,
                        plan_free_tier=plan.free_tier,
                    )
                    additional_cost = calculate_cost(
                        meter_name,
                        quantity,
                        provider=provider,
                        model=model,
                        plan_pricing_config=plan.pricing_config,
                        plan_provider=plan.provider,
                        plan_pricing_model=plan.pricing_model.value,
                        plan_free_tier=plan.free_tier,
                        current_usage=meter_total_before,
                    )
                    allowed, reason = check_budget_cap(
                        current_cost, additional_cost, budget.cap
                    )
                    if not allowed:
                        try:
                            meta = (
                                json.loads(metadata_raw)
                                if isinstance(metadata_raw, str)
                                else metadata_raw or {}
                            )
                        except Exception:
                            meta = {}
                        ts = (
                            datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                            if timestamp
                            else datetime.now(timezone.utc)
                        )
                        ev_rej = UsageEvent(
                            tenant_id=tenant_id,
                            customer_id=customer_id,
                            meter_name=meter_name,
                            quantity=quantity,
                            event_id=event_id,
                            timestamp=ts,
                            metadata=meta,
                            provider=provider,
                            model=model,
                            status=UsageEventStatus.REJECTED,
                        )
                        await ev_rej.insert()
                        await log_ingestion_budget_blocked(
                            tenant_id, event_id, customer_id, reason or ""
                        )
                        alert = await Alert(
                            customer_id=customer_id,
                            type=AlertType.LIMIT_EXCEEDED,
                            payload={
                                "customer_id": customer_id,
                                "budget_cap": float(budget.cap),
                                "current_cost": float(current_cost + additional_cost),
                            },
                        ).insert()
                        await _enqueue_webhook(
                            redis_client,
                            tenant_id,
                            "limit_exceeded",
                            {
                                "customer_id": customer_id,
                                "budget_cap": float(budget.cap),
                                "current_cost": float(current_cost + additional_cost),
                            },
                            alert_id=str(alert.id),
                        )
                        return

                # Hard limit check (FR-008)
                if plan.entitlements:
                    allowed, reason = check_hard_limit(
                        meter_name,
                        quantity,
                        usage,
                        plan.entitlements,
                    )
                    if not allowed:
                        try:
                            meta = (
                                json.loads(metadata_raw)
                                if isinstance(metadata_raw, str)
                                else metadata_raw or {}
                            )
                        except Exception:
                            meta = {}
                        ts = (
                            datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                            if timestamp
                            else datetime.now(timezone.utc)
                        )
                        ev_rej = UsageEvent(
                            tenant_id=tenant_id,
                            customer_id=customer_id,
                            meter_name=meter_name,
                            quantity=quantity,
                            event_id=event_id,
                            timestamp=ts,
                            metadata=meta,
                            provider=provider,
                            model=model,
                            status=UsageEventStatus.REJECTED,
                        )
                        await ev_rej.insert()
                        await log_ingestion_hard_limit_blocked(
                            tenant_id, event_id, customer_id, meter_name, reason or ""
                        )
                        limits = (
                            plan.entitlements.get(meter_name)
                            if isinstance(plan.entitlements, dict)
                            else None
                        )
                        hard = (
                            limits.get("hard_limit")
                            if isinstance(limits, dict) and limits
                            else None
                        )
                        meter_usage = meter_total_before + quantity
                        alert = await Alert(
                            customer_id=customer_id,
                            type=AlertType.LIMIT_EXCEEDED,
                            payload={
                                "customer_id": customer_id,
                                "meter_name": meter_name,
                                "current_usage": float(meter_usage),
                                "limit": float(hard) if hard is not None else None,
                            },
                        ).insert()
                        await _enqueue_webhook(
                            redis_client,
                            tenant_id,
                            "limit_exceeded",
                            {
                                "customer_id": customer_id,
                                "meter_name": meter_name,
                                "current_usage": float(meter_usage),
                                "limit": float(hard) if hard is not None else None,
                            },
                            alert_id=str(alert.id),
                        )
                        return

    # Parse metadata
    try:
        metadata = json.loads(metadata_raw) if isinstance(metadata_raw, str) else metadata_raw or {}
    except Exception:
        metadata = {}

    # Insert UsageEvent (unique index will catch races)
    try:
        ts = datetime.fromisoformat(timestamp.replace("Z", "+00:00")) if timestamp else datetime.now(timezone.utc)
        ev = UsageEvent(
            tenant_id=tenant_id,
            customer_id=customer_id,
            meter_name=meter_name,
            quantity=quantity,
            event_id=event_id,
            timestamp=ts,
            metadata=metadata,
            provider=provider,
            model=model,
            status=UsageEventStatus.RECORDED,
        )
        await ev.insert()
    except Exception:
        # Likely duplicate (unique index) — another worker got it
        return

    # Update Wallet usage_balance
    wallet = await Wallet.find_one(Wallet.customer_id == customer_id)
    if not wallet:
        return
    usage = dict(wallet.usage_balance)
    meter_data = usage.get(meter_name)
    # Unified structure: { "provider|model": quantity } or { "default": quantity }
    if isinstance(meter_data, dict):
        sub = dict(meter_data)
    elif meter_data is not None and meter_data != "":
        sub = {"default": str(meter_data)}
    else:
        sub = {}
    key = f"{provider}|{model}" if (provider and model) else "default"
    current = Decimal(str(sub.get(key, 0)))
    # Total usage for this meter before adding current event
    meter_total_before = sum(
        Decimal(str(v)) for v in sub.values() if v is not None and str(v).strip()
    )
    sub[key] = str(current + quantity)
    usage[meter_name] = sub
    wallet.usage_balance = usage

    # Prepaid credit deduction (FR-023): deduct cost from credit_balance when usage consumed
    customer = await Customer.find_one(
        Customer.id == customer_id,
        Customer.tenant_id == tenant_id,
    )
    if customer:
        plan = await Plan.find_one(
            Plan.id == customer.plan_id,
            Plan.tenant_id == tenant_id,
        )
        if plan:
            to_deduct = Decimal("0")
            if plan.pricing_model == PricingModel.PREPAID:
                meter_config = (plan.pricing_config or {}).get(meter_name, {})
                if isinstance(meter_config, dict):
                    credits_per_unit = Decimal(str(meter_config.get("credits_per_unit", 0)))
                else:
                    credits_per_unit = Decimal("0")
                to_deduct = quantity * credits_per_unit
            else:
                to_deduct = calculate_cost(
                    meter_name,
                    quantity,
                    provider=provider,
                    model=model,
                    plan_pricing_config=plan.pricing_config,
                    plan_provider=plan.provider,
                    plan_pricing_model=plan.pricing_model.value,
                    plan_free_tier=plan.free_tier,
                    current_usage=meter_total_before,
                )
            if to_deduct > 0:
                wallet.credit_balance = wallet.credit_balance - to_deduct

    await wallet.save()

    await log_ingestion_recorded(
        tenant_id, event_id, customer_id, meter_name, str(quantity)
    )

    # Budget threshold webhooks (FR-018): fire usage_threshold when crossing thresholds
    budget = await Budget.find_one(Budget.customer_id == customer_id)
    if budget and budget.alert_thresholds and budget.cap > 0:
        customer = await Customer.find_one(
            Customer.id == customer_id,
            Customer.tenant_id == tenant_id,
        )
        if customer:
            plan = await Plan.find_one(
                Plan.id == customer.plan_id,
                Plan.tenant_id == tenant_id,
            )
            if plan:
                current_cost = calculate_cost_from_usage_balance(
                    wallet.usage_balance,
                    plan_provider=plan.provider,
                    plan_pricing_config=plan.pricing_config,
                    plan_pricing_model=plan.pricing_model.value,
                    plan_free_tier=plan.free_tier,
                )
                thresholds = get_thresholds_to_fire(
                    current_cost, budget.cap, budget.alert_thresholds
                )
                cycle_start = wallet.billing_cycle_start
                for thresh in thresholds:
                    existing = await Alert.find_one(
                        Alert.customer_id == customer_id,
                        Alert.type == AlertType.USAGE_THRESHOLD,
                        Alert.threshold == thresh,
                        Alert.created_at >= datetime.combine(cycle_start, datetime.min.time()),
                    )
                    if not existing:
                        limit_val = float(budget.cap * Decimal(str(thresh)))
                        payload = {
                            "customer_id": customer_id,
                            "meter_name": "total_spend",
                            "current_usage": float(current_cost),
                            "threshold": thresh,
                            "limit": limit_val,
                        }
                        alert = await Alert(
                            customer_id=customer_id,
                            type=AlertType.USAGE_THRESHOLD,
                            threshold=thresh,
                            payload=payload,
                        ).insert()
                        await _enqueue_webhook(
                            redis_client,
                            tenant_id,
                            "usage_threshold",
                            payload,
                            alert_id=str(alert.id),
                        )


async def run_ingestion_worker():
    """Main worker loop: XREAD from stream, process messages."""
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/meterstack")
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    client = AsyncMongoClient(mongo_uri)
    parsed = urlparse(mongo_uri)
    db_name = (parsed.path or "/meterstack").strip("/") or "meterstack"
    db = client[db_name]
    await init_beanie(
        database=db,
        document_models=[
            UsageEvent,
            Wallet,
            AuditLog,
            Customer,
            Plan,
            Budget,
            Alert,
        ],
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
                    data = fields if isinstance(fields, dict) else dict(zip(fields[::2], fields[1::2]))
                    await process_event(msg_id, data, r)
                    await r.xdel(STREAM, msg_id)
        except Exception as e:
            print(f"Ingestion worker error: {e}")
            await asyncio.sleep(5)


if __name__ == "__main__":
    import asyncio

    asyncio.run(run_ingestion_worker())
