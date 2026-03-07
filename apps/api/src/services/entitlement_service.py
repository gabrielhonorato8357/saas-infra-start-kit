"""Entitlement service — hard/soft limit checks per meter (FR-008).
Budget cap checks per customer (FR-017, FR-018).

- Hard limit: block usage when exceeded
- Soft limit: alert only, usage allowed
- Budget cap: block when spend >= cap
- Budget thresholds: fire webhooks at e.g. 80%, 100%
"""

from decimal import Decimal


def _get_meter_usage(usage_balance: dict, meter_name: str) -> Decimal:
    """Sum total quantity for a meter from usage_balance."""
    val = usage_balance.get(meter_name)
    if val is None:
        return Decimal("0")
    if isinstance(val, dict):
        return sum(Decimal(str(v)) for v in val.values() if v)
    return Decimal(str(val)) if val else Decimal("0")


def check_hard_limit(
    meter_name: str,
    quantity: Decimal,
    usage_balance: dict,
    entitlements: dict,
) -> tuple[bool, str | None]:
    """Check if adding quantity would exceed hard limit.

    Returns:
        (allowed, reason): allowed=True if within limit; reason set when blocked
    """
    limits = entitlements.get(meter_name) if isinstance(entitlements, dict) else None
    if not limits or not isinstance(limits, dict):
        return True, None

    hard = limits.get("hard_limit")
    if hard is None:
        return True, None

    cap = Decimal(str(hard))
    current = _get_meter_usage(usage_balance, meter_name)
    if current + quantity > cap:
        return False, f"hard_limit_exceeded:{meter_name}:{cap}"
    return True, None


def check_soft_limit(
    meter_name: str,
    quantity: Decimal,
    usage_balance: dict,
    entitlements: dict,
) -> tuple[bool, Decimal | None]:
    """Check if adding quantity would exceed soft limit (for alerting).

    Returns:
        (exceeded, threshold): exceeded=True if soft limit crossed; threshold value when crossed
    """
    limits = entitlements.get(meter_name) if isinstance(entitlements, dict) else None
    if not limits or not isinstance(limits, dict):
        return False, None

    soft = limits.get("soft_limit")
    if soft is None:
        return False, None

    threshold = Decimal(str(soft))
    current = _get_meter_usage(usage_balance, meter_name)
    before = current <= threshold
    after = current + quantity > threshold
    if before and after:
        return True, threshold
    return False, None


def check_budget_cap(
    current_cost: Decimal,
    additional_cost: Decimal,
    budget_cap: Decimal,
) -> tuple[bool, str | None]:
    """Check if adding cost would exceed budget cap.

    Returns:
        (allowed, reason): allowed=True if within cap; reason when blocked.
    """
    if budget_cap <= 0:
        return True, None
    if current_cost + additional_cost > budget_cap:
        return False, f"budget_cap_exceeded:{budget_cap}"
    return True, None


def get_thresholds_to_fire(
    current_cost: Decimal,
    budget_cap: Decimal,
    alert_thresholds: list[float],
) -> list[float]:
    """Return thresholds that current_cost has crossed (cost/cap >= threshold).

    Only returns thresholds in (0, 1] that are crossed.
    Caller should verify no Alert already exists for each.
    """
    if budget_cap <= 0 or not alert_thresholds:
        return []
    ratio = float(current_cost / budget_cap)
    crossed = []
    for t in alert_thresholds:
        if isinstance(t, (int, float)) and 0 < t <= 1 and ratio >= t:
            crossed.append(float(t))
    return sorted(set(crossed))
