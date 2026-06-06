"""Audit service — log billing-critical operations (FR-005)."""

from models.audit_log import AuditLog


async def log_audit_event(
    *,
    tenant_id: str,
    operation: str,
    entity_type: str,
    entity_id: str | None = None,
    reason: str | None = None,
    payload: dict | None = None,
) -> None:
    """Log an audit event without allowing audit failures to block the caller."""
    try:
        await AuditLog(
            tenant_id=tenant_id,
            operation=operation,
            entity_type=entity_type,
            entity_id=entity_id,
            reason=reason,
            payload=payload or {},
        ).insert()
    except Exception:
        pass


async def log_ingestion_accepted(
    tenant_id: str,
    event_id: str,
    customer_id: str,
    meter_name: str,
    quantity: str,
) -> None:
    """Log ingestion acceptance (enqueued for processing)."""
    try:
        await AuditLog(
            tenant_id=tenant_id,
            operation="ingestion_accepted",
            entity_type="usage_event",
            entity_id=event_id,
            payload={
                "customer_id": customer_id,
                "meter_name": meter_name,
                "quantity": quantity,
            },
        ).insert()
    except Exception:
        pass  # Audit must not block ingestion


async def log_ingestion_rejected(
    tenant_id: str,
    event_id: str | None,
    reason: str,
    payload: dict | None = None,
) -> None:
    """Log ingestion rejection."""
    try:
        await AuditLog(
            tenant_id=tenant_id,
            operation="ingestion_rejected",
            entity_type="usage_event",
            entity_id=event_id,
            reason=reason,
            payload=payload or {},
        ).insert()
    except Exception:
        pass


async def log_ingestion_recorded(
    tenant_id: str,
    event_id: str,
    customer_id: str,
    meter_name: str,
    quantity: str,
) -> None:
    """Log ingestion recorded by worker (usage applied)."""
    try:
        await AuditLog(
            tenant_id=tenant_id,
            operation="ingestion_recorded",
            entity_type="usage_event",
            entity_id=event_id,
            payload={
                "customer_id": customer_id,
                "meter_name": meter_name,
                "quantity": quantity,
            },
        ).insert()
    except Exception:
        pass


async def log_ingestion_hard_limit_blocked(
    tenant_id: str,
    event_id: str,
    customer_id: str,
    meter_name: str,
    reason: str,
) -> None:
    """Log ingestion blocked by hard entitlement limit."""
    try:
        await AuditLog(
            tenant_id=tenant_id,
            operation="ingestion_blocked_hard_limit",
            entity_type="usage_event",
            entity_id=event_id,
            reason=reason,
            payload={"customer_id": customer_id, "meter_name": meter_name},
        ).insert()
    except Exception:
        pass


async def log_ingestion_duplicate(
    tenant_id: str,
    event_id: str,
) -> None:
    """Log duplicate event skipped (idempotency)."""
    try:
        await AuditLog(
            tenant_id=tenant_id,
            operation="ingestion_duplicate_skipped",
            entity_type="usage_event",
            entity_id=event_id,
            reason="idempotency",
        ).insert()
    except Exception:
        pass


async def log_ingestion_budget_blocked(
    tenant_id: str,
    event_id: str,
    customer_id: str,
    reason: str,
) -> None:
    """Log ingestion blocked by budget cap."""
    try:
        await AuditLog(
            tenant_id=tenant_id,
            operation="ingestion_blocked_budget",
            entity_type="usage_event",
            entity_id=event_id,
            reason=reason,
            payload={"customer_id": customer_id},
        ).insert()
    except Exception:
        pass


async def log_invoice_generated(
    tenant_id: str,
    invoice_id: str,
    customer_id: str,
    period_start: str,
    period_end: str,
    subtotal: str,
    amount_due: str,
    status: str,
) -> None:
    """Log invoice generation (FR-005)."""
    try:
        await AuditLog(
            tenant_id=tenant_id,
            operation="invoice_generated",
            entity_type="invoice",
            entity_id=invoice_id,
            payload={
                "customer_id": customer_id,
                "period_start": period_start,
                "period_end": period_end,
                "subtotal": subtotal,
                "amount_due": amount_due,
                "status": status,
            },
        ).insert()
    except Exception:
        pass
