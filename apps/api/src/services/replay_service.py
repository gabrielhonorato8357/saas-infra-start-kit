"""Event replay service — idempotent reprocessing from UsageEvent store (FR-036)."""

from datetime import date, datetime
from decimal import Decimal

from models.usage_event import UsageEvent, UsageEventStatus
from models.wallet import Wallet


def _build_usage_from_events(events: list[UsageEvent]) -> dict:
    """Rebuild usage_balance dict from RECORDED events. Same structure as ingestion worker."""
    usage: dict[str, dict[str, str]] = {}
    for ev in events:
        meter_name = ev.meter_name
        qty = ev.quantity
        key = f"{ev.provider}|{ev.model}" if (ev.provider and ev.model) else "default"
        meter_data = usage.get(meter_name)
        if isinstance(meter_data, dict):
            sub = dict(meter_data)
        else:
            sub = {}
        current = Decimal(str(sub.get(key, 0)))
        sub[key] = str(current + qty)
        usage[meter_name] = sub
    return usage


async def replay_usage_for_customer(
    tenant_id: str,
    customer_id: str,
    period_start: date,
    period_end: date,
) -> dict:
    """Recompute wallet.usage_balance from RECORDED UsageEvents in the given period.

    Idempotent: multiple runs produce the same result.
    Returns { "customer_id": str, "events_processed": int, "usage_balance": dict }.
    """
    start_dt = datetime.combine(period_start, datetime.min.time())
    end_dt = datetime.combine(period_end, datetime.max.time())

    events = (
        await UsageEvent.find(
            UsageEvent.tenant_id == tenant_id,
            UsageEvent.customer_id == customer_id,
            UsageEvent.status == UsageEventStatus.RECORDED,
            UsageEvent.timestamp >= start_dt,
            UsageEvent.timestamp <= end_dt,
        )
        .sort(UsageEvent.timestamp)
        .to_list()
    )

    usage = _build_usage_from_events(events)

    wallet = await Wallet.find_one(Wallet.customer_id == customer_id)
    if wallet:
        wallet.usage_balance = usage
        await wallet.save()

    ub = {k: dict(v) if isinstance(v, dict) else v for k, v in usage.items()}
    return {
        "customer_id": customer_id,
        "events_processed": len(events),
        "usage_balance": ub,
    }


async def replay_usage_for_tenant(
    tenant_id: str,
    period_start: date,
    period_end: date,
) -> list[dict]:
    """Recompute usage_balance for all customers in tenant with events in the period."""
    start_dt = datetime.combine(period_start, datetime.min.time())
    end_dt = datetime.combine(period_end, datetime.max.time())

    events = (
        await UsageEvent.find(
            UsageEvent.tenant_id == tenant_id,
            UsageEvent.status == UsageEventStatus.RECORDED,
            UsageEvent.timestamp >= start_dt,
            UsageEvent.timestamp <= end_dt,
        )
        .sort(UsageEvent.timestamp)
        .to_list()
    )

    by_customer: dict[str, list[UsageEvent]] = {}
    for ev in events:
        by_customer.setdefault(ev.customer_id, []).append(ev)

    results = []
    for customer_id, evs in by_customer.items():
        usage = _build_usage_from_events(evs)
        wallet = await Wallet.find_one(Wallet.customer_id == customer_id)
        if wallet:
            wallet.usage_balance = usage
            await wallet.save()
        ub = {k: dict(v) if isinstance(v, dict) else v for k, v in usage.items()}
        results.append({
            "customer_id": customer_id,
            "events_processed": len(evs),
            "usage_balance": ub,
        })
    return results
