"""Events routes — POST /v1/events (usage ingestion)."""

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel

from api.errors import APIError
from api.middleware.auth import get_api_key, get_tenant_context
from services.ingestion_service import ingest_events

router = APIRouter(prefix="/events", tags=["events"])


class SingleEvent(BaseModel):
    """Single usage event."""

    event_id: str
    customer_id: str
    meter_name: str
    quantity: float
    timestamp: str
    provider: str | None = None
    model: str | None = None
    metadata: dict | None = None


class BatchEvents(BaseModel):
    """Batch of usage events."""

    events: list[SingleEvent]


class IngestResponse(BaseModel):
    """Ingestion response."""

    accepted: int
    rejected: int
    errors: list[dict]


@router.post("", response_model=IngestResponse, status_code=status.HTTP_202_ACCEPTED)
async def post_events(
    request: Request,
    body: SingleEvent | BatchEvents,
    _: str = Depends(get_api_key),
    context: dict = Depends(get_tenant_context),
):
    """Ingest one or more usage events. Idempotent via event_id. Returns 202 Accepted."""
    queue = getattr(request.app.state, "queue", None)
    if not queue:
        raise APIError(status_code=503, code="service_unavailable", message="Queue not available")

    tenant_id = context.get("tenant_id")
    if not tenant_id:
        raise APIError(
            status_code=400,
            code="invalid_context",
            message="Use a tenant-scoped API key for events (operator keys cannot emit)",
        )
    single = isinstance(body, SingleEvent)
    events_list = [body.model_dump()] if single else [e.model_dump() for e in body.events]

    accepted, rejected, errors = await ingest_events(
        tenant_id=tenant_id,
        events=events_list,
        queue_push=queue.push,
    )
    return IngestResponse(accepted=accepted, rejected=rejected, errors=errors)

