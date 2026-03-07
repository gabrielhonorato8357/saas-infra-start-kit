"""Pricing service — resolve rates from plan or provider registry.

Supports pricing models: flat, per_unit, tiered, volume, prepaid (FR-007).
Integrates free tier: no charge when usage within allowance (FR-010).
"""

from decimal import Decimal
from typing import Any

from config.provider_pricing_loader import get_rate as get_provider_rate


def _get_free_allowance(free_tier: dict | None, meter_name: str) -> Decimal:
    """Return free allowance for meter from free_tier config."""
    if not free_tier:
        return Decimal("0")
    if meter_name in free_tier:
        return Decimal(str(free_tier[meter_name]))
    for key in ("meters", "allowance"):
        sub = free_tier.get(key)
        if isinstance(sub, dict) and meter_name in sub:
            return Decimal(str(sub[meter_name]))
    return Decimal("0")


def _get_meter_total(usage_balance: dict, meter_name: str) -> Decimal:
    """Sum total quantity for a meter from usage_balance."""
    val = usage_balance.get(meter_name)
    if val is None:
        return Decimal("0")
    if isinstance(val, dict):
        return sum(Decimal(str(v)) for v in val.values() if v)
    return Decimal(str(val)) if val else Decimal("0")


def _get_rate(
    meter_config: Any,
    provider: str | None,
    model: str | None,
    plan_provider: str | None,
) -> Decimal:
    """Get per-unit rate from meter config or provider registry."""
    if plan_provider and (provider or model):
        p = provider or plan_provider
        m = model or "gpt-3.5-turbo"
        rates = get_provider_rate(p, m)
        if rates:
            inp, out = rates
            return Decimal(str((inp + out) / 2)) / Decimal("1000000")
    if isinstance(meter_config, dict) and "rate" in meter_config:
        return Decimal(str(meter_config["rate"]))
    if isinstance(meter_config, (int, float)):
        return Decimal(str(meter_config))
    return Decimal("0")


def calculate_cost(
    meter_name: str,
    quantity: Decimal,
    *,
    provider: str | None = None,
    model: str | None = None,
    plan_pricing_config: dict | None = None,
    plan_provider: str | None = None,
    plan_pricing_model: str = "per_unit",
    plan_free_tier: dict | None = None,
    current_usage: Decimal = Decimal("0"),
) -> Decimal:
    """Calculate cost for a single usage quantity."""
    allowance = _get_free_allowance(plan_free_tier, meter_name)
    chargeable = max(Decimal("0"), current_usage + quantity - allowance) - max(
        Decimal("0"), current_usage - allowance
    )
    if chargeable <= 0:
        return Decimal("0")

    if plan_pricing_model == "flat":
        return Decimal("0")
    if plan_pricing_model == "prepaid":
        return Decimal("0")

    meter_config = (plan_pricing_config or {}).get(meter_name)
    rate = _get_rate(meter_config or {}, provider, model, plan_provider)
    if rate == 0 and plan_provider and (provider or model):
        rate = _get_rate({}, provider, model, plan_provider)

    if plan_pricing_model == "per_unit":
        return chargeable * rate

    if plan_pricing_model in ("tiered", "volume"):
        tiers = []
        if isinstance(meter_config, dict) and "tiers" in meter_config:
            tiers = meter_config["tiers"]
        if not tiers:
            return chargeable * rate
        return _cost_tiered(
            current_usage - allowance,
            chargeable,
            tiers,
            plan_pricing_model,
        )

    return chargeable * rate


def _cost_tiered(
    usage_before: Decimal,
    quantity: Decimal,
    tiers: list[dict],
    model_type: str,
) -> Decimal:
    """Tiered: each unit at its tier rate. Volume: same (rate per unit in tier)."""
    sorted_tiers = sorted(
        tiers,
        key=lambda t: float(t.get("up_to") or float("inf")),
    )
    cost = Decimal("0")
    # usage_before = already-billed usage (after free tier)
    # quantity = new usage to price
    remaining = quantity
    cursor = usage_before
    for tier in sorted_tiers:
        up_to = tier.get("up_to")
        if up_to is None:
            tier_end = cursor + remaining
        else:
            tier_end = min(Decimal(str(up_to)), cursor + remaining)
        tier_rate = Decimal(str(tier.get("rate", 0)))
        tier_usage = max(Decimal("0"), tier_end - cursor)
        tier_usage = min(tier_usage, remaining)
        cost += tier_usage * tier_rate
        remaining -= tier_usage
        cursor = tier_end
        if remaining <= 0:
            break
    return cost


def calculate_cost_from_usage_balance(
    usage_balance: dict,
    *,
    plan_provider: str | None = None,
    plan_pricing_config: dict | None = None,
    plan_pricing_model: str = "per_unit",
    plan_free_tier: dict | None = None,
) -> Decimal:
    """Calculate total cost from usage_balance. Handles provider|model structure."""
    if plan_pricing_model == "flat":
        return Decimal("0")
    if plan_pricing_model == "prepaid":
        return Decimal("0")

    total = Decimal("0")
    for meter_name in usage_balance:
        meter_total = _get_meter_total(usage_balance, meter_name)
        allowance = _get_free_allowance(plan_free_tier, meter_name)
        chargeable = max(Decimal("0"), meter_total - allowance)
        if chargeable <= 0:
            continue

        meter_config = (plan_pricing_config or {}).get(meter_name)
        if plan_pricing_model in ("tiered", "volume"):
            tiers = (isinstance(meter_config, dict) and meter_config.get("tiers")) or []
            if tiers:
                total += _cost_tiered(Decimal("0"), chargeable, tiers, plan_pricing_model)
                continue
        rate = _get_rate(meter_config or {}, None, None, plan_provider)
        if rate > 0:
            total += chargeable * rate
            continue
        # Per provider|model: iterate sub-keys
        val = usage_balance.get(meter_name)
        if isinstance(val, dict):
            billed = Decimal("0")
            for key, qty_str in val.items():
                qty = Decimal(str(qty_str or 0))
                provider, model = None, None
                if key != "default":
                    parts = key.split("|", 1)
                    provider = parts[0] if parts else None
                    model = parts[1] if len(parts) > 1 else None
                chargeable_part = max(Decimal("0"), billed + qty - allowance) - max(
                    Decimal("0"), billed - allowance
                )
                if chargeable_part > 0:
                    rate = _get_rate(
                        meter_config or {}, provider, model, plan_provider
                    )
                    total += chargeable_part * rate
                billed += qty
        else:
            total += chargeable * _get_rate(meter_config or {}, None, None, plan_provider)

    return total


def compute_invoice_line_items(
    usage_balance: dict,
    *,
    plan_provider: str | None = None,
    plan_pricing_config: dict | None = None,
    plan_pricing_model: str = "per_unit",
    plan_free_tier: dict | None = None,
) -> list[dict]:
    """Return line items for invoice: [{meter_name, quantity, amount, description}, ...]."""
    if plan_pricing_model in ("flat", "prepaid"):
        return []

    items: list[dict] = []
    for meter_name in usage_balance:
        meter_total = _get_meter_total(usage_balance, meter_name)
        allowance = _get_free_allowance(plan_free_tier, meter_name)
        chargeable = max(Decimal("0"), meter_total - allowance)
        if chargeable <= 0:
            continue

        meter_config = (plan_pricing_config or {}).get(meter_name)
        if plan_pricing_model in ("tiered", "volume"):
            tiers = (isinstance(meter_config, dict) and meter_config.get("tiers")) or []
            if tiers:
                cost = _cost_tiered(Decimal("0"), chargeable, tiers, plan_pricing_model)
            else:
                rate = _get_rate(meter_config or {}, None, None, plan_provider)
                cost = chargeable * rate
        else:
            val = usage_balance.get(meter_name)
            if isinstance(val, dict):
                cost = Decimal("0")
                billed = Decimal("0")
                for key, qty_str in val.items():
                    qty = Decimal(str(qty_str or 0))
                    provider, model = None, None
                    if key != "default":
                        parts = key.split("|", 1)
                        provider = parts[0] if parts else None
                        model = parts[1] if len(parts) > 1 else None
                    chargeable_part = max(
                        Decimal("0"), billed + qty - allowance
                    ) - max(Decimal("0"), billed - allowance)
                    if chargeable_part > 0:
                        rate = _get_rate(
                            meter_config or {}, provider, model, plan_provider
                        )
                        cost += chargeable_part * rate
                    billed += qty
            else:
                rate = _get_rate(meter_config or {}, None, None, plan_provider)
                cost = chargeable * rate

        if cost > 0:
            items.append({
                "meter_name": meter_name,
                "quantity": float(chargeable),
                "amount": float(cost),
                "description": f"{meter_name}: {chargeable}",
            })
    return items
