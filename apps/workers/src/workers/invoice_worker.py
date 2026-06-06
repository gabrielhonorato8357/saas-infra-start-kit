"""Invoice generation worker — aggregate usage by cycle, apply pricing, sync to provider (FR-024)."""

import asyncio
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

# Ensure api models are importable (monorepo)
_api_src = Path(__file__).resolve().parent.parent.parent.parent / "api" / "src"
if _api_src.exists():
    sys.path.insert(0, str(_api_src))

from beanie import init_beanie
from pymongo import AsyncMongoClient

from models.customer import Customer
from models.invoice import Invoice, InvoiceStatus
from models.plan import Plan
from models.wallet import Wallet

from services.audit_service import log_invoice_generated
from services.pricing_service import (
    calculate_cost_from_usage_balance,
    compute_invoice_line_items,
)

WEBHOOK_STREAM = "meterstack:webhook_events"
MAX_SYNC_RETRIES = 3


def _get_payment_adapter():
    """Return Stripe adapter if key set, else manual (self-hosted)."""
    if os.getenv("STRIPE_SECRET_KEY"):
        from adapters.stripe_adapter import StripeAdapter

        return StripeAdapter()
    from adapters.manual_invoice_adapter import ManualInvoiceAdapter

    return ManualInvoiceAdapter()


async def _enqueue_webhook(redis_client, tenant_id: str, event_type: str, payload: dict) -> None:
    """Push webhook event to Redis stream for delivery worker."""
    try:
        data = {
            "tenant_id": tenant_id,
            "event_type": event_type,
            "payload": json.dumps(payload),
        }
        await redis_client.xadd(WEBHOOK_STREAM, data)
    except Exception:
        pass


def _next_cycle(period_start: date, period_end: date) -> tuple[date, date]:
    """Advance to next billing cycle (monthly)."""
    next_start = period_end + timedelta(days=1)
    # Approximate: add 1 month
    if next_start.month == 12:
        next_end = next_start.replace(year=next_start.year + 1, month=1, day=28)
    else:
        next_end = next_start.replace(month=next_start.month + 1)
    # Keep same day of month if possible
    orig_day = period_start.day
    try:
        next_end = next_end.replace(day=min(orig_day, 28))
    except ValueError:
        pass
    return next_start, next_end


async def process_customer_invoice(
    wallet: Wallet,
    customer: Customer,
    plan: Plan,
    redis_client,
    payment_adapter,
) -> bool:
    """Generate invoice for one customer. Returns True on success."""
    tenant_id = customer.tenant_id
    customer_id = customer.id
    period_start = wallet.billing_cycle_start
    period_end = wallet.billing_cycle_end

    # Skip if already invoiced for this period
    existing = await Invoice.find_one(
        Invoice.customer_id == customer_id,
        Invoice.period_start == period_start,
        Invoice.period_end == period_end,
    )
    if existing:
        return True

    # Calculate subtotal from usage_balance
    subtotal = calculate_cost_from_usage_balance(
        wallet.usage_balance,
        plan_provider=plan.provider,
        plan_pricing_config=plan.pricing_config,
        plan_pricing_model=plan.pricing_model.value,
        plan_free_tier=plan.free_tier,
    )
    line_items = compute_invoice_line_items(
        wallet.usage_balance,
        plan_provider=plan.provider,
        plan_pricing_config=plan.pricing_config,
        plan_pricing_model=plan.pricing_model.value,
        plan_free_tier=plan.free_tier,
    )

    # Apply prepaid credits (FR-023): amount_due = max(0, subtotal - credit_balance)
    credit_balance = wallet.credit_balance
    credits_applied = min(credit_balance, subtotal)
    amount_due = max(Decimal("0"), subtotal - credits_applied)

    invoice = Invoice(
        customer_id=customer_id,
        period_start=period_start,
        period_end=period_end,
        subtotal=subtotal,
        credits_applied=credits_applied,
        amount_due=amount_due,
        status=InvoiceStatus.FINALIZED,
        line_items=line_items,
    )
    await invoice.insert()

    # Sync to payment provider (T051: retry on failure)
    last_error = None
    for attempt in range(MAX_SYNC_RETRIES):
        try:
            provider_customer_id = await payment_adapter.ensure_customer(
                customer_id=customer_id,
                tenant_id=tenant_id,
                email=customer.email,
                name=customer.name or customer.external_id,
            )
            result = await payment_adapter.create_invoice(
                customer_id=customer_id,
                provider_customer_id=provider_customer_id,
                amount=amount_due,
                currency="usd",
                period_start=str(period_start),
                period_end=str(period_end),
                line_items=[
                    {"amount": li["amount"], "description": li["description"]}
                    for li in line_items
                ]
                or [{"amount": 0, "description": "Usage"}],
                metadata={"meterstack_invoice_id": invoice.id},
            )
            invoice.provider_invoice_id = result.get("invoice_id")
            invoice.status = InvoiceStatus.SYNCED
            invoice.sync_attempts = attempt + 1
            break
        except Exception as e:
            last_error = str(e)
            invoice.sync_attempts = attempt + 1
            invoice.last_sync_error = last_error
            if attempt < MAX_SYNC_RETRIES - 1:
                await asyncio.sleep(2 ** attempt)
            else:
                invoice.status = InvoiceStatus.FAILED
    invoice.updated_at = datetime.now(timezone.utc)
    await invoice.save()

    # Update wallet: deduct credits applied, reset usage, advance cycle
    wallet.credit_balance = credit_balance - credits_applied
    wallet.usage_balance = {}
    next_start, next_end = _next_cycle(period_start, period_end)
    wallet.billing_cycle_start = next_start
    wallet.billing_cycle_end = next_end
    wallet.updated_at = datetime.now(timezone.utc)
    await wallet.save()

    await log_invoice_generated(
        tenant_id=tenant_id,
        invoice_id=invoice.id,
        customer_id=customer_id,
        period_start=str(period_start),
        period_end=str(period_end),
        subtotal=str(subtotal),
        amount_due=str(amount_due),
        status=invoice.status.value,
    )

    await _enqueue_webhook(
        redis_client,
        tenant_id,
        "invoice_generated",
        {
            "invoice_id": invoice.id,
            "customer_id": customer_id,
            "period_start": str(period_start),
            "period_end": str(period_end),
            "amount": float(amount_due),
            "status": invoice.status.value,
        },
    )
    return True


async def run_invoice_cycle(redis_client, payment_adapter) -> None:
    """Run one invoice cycle: find due wallets, generate invoices."""
    today = date.today()
    wallets = await Wallet.find(Wallet.billing_cycle_end <= today).to_list()
    for wallet in wallets:
        customer = await Customer.find_one(Customer.id == wallet.customer_id)
        if not customer:
            continue
        plan = await Plan.find_one(
            Plan.id == customer.plan_id,
            Plan.tenant_id == customer.tenant_id,
        )
        if not plan:
            continue
        try:
            await process_customer_invoice(
                wallet, customer, plan, redis_client, payment_adapter
            )
        except Exception as e:
            print(f"Invoice failed customer {wallet.customer_id}: {e}")


async def run_invoice_worker():
    """Main worker loop: run invoice cycle periodically (e.g. hourly)."""
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/meterstack")
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    interval_min = int(os.getenv("INVOICE_INTERVAL_MIN", "60"))

    from urllib.parse import urlparse

    client = AsyncMongoClient(mongo_uri)
    parsed = urlparse(mongo_uri)
    db_name = (parsed.path or "/meterstack").strip("/") or "meterstack"
    db = client[db_name]
    await init_beanie(
        database=db,
        document_models=[Wallet, Customer, Plan, Invoice],
    )

    import redis.asyncio as redis

    r = redis.from_url(redis_url, decode_responses=True)
    payment_adapter = _get_payment_adapter()

    while True:
        try:
            await run_invoice_cycle(r, payment_adapter)
        except Exception as e:
            print(f"Invoice worker error: {e}")
        await asyncio.sleep(interval_min * 60)


if __name__ == "__main__":
    asyncio.run(run_invoice_worker())
