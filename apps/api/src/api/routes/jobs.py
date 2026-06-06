"""Background job routes."""

import json
from uuid import uuid4

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel

from api.errors import APIError
from api.middleware.auth import get_auth_context
from services.audit_service import log_audit_event

BACKGROUND_JOB_STREAM = "meterstack:background_jobs"

router = APIRouter(prefix="/jobs", tags=["jobs"])


class ExampleJobRequest(BaseModel):
    """Example background job request."""

    message: str = "hello from MeterStack"


class JobResponse(BaseModel):
    """Queued background job response."""

    id: str
    stream: str
    status: str


@router.post("/example", response_model=JobResponse, status_code=status.HTTP_202_ACCEPTED)
async def enqueue_example_job(
    body: ExampleJobRequest,
    request: Request,
    context: dict = Depends(get_auth_context),
):
    """Queue an example background job on Redis Streams."""
    queue = getattr(request.app.state, "queue", None)
    if not queue:
        raise APIError(status_code=503, code="queue_unavailable", message="Queue unavailable")

    job_id = str(uuid4())
    tenant_id = context.get("tenant_id") or "system"
    user_id = context.get("user_id")
    await queue.push(
        BACKGROUND_JOB_STREAM,
        {
            "job_id": job_id,
            "job_type": "example.echo",
            "tenant_id": tenant_id,
            "user_id": user_id or "",
            "payload": json.dumps({"message": body.message}),
        },
    )
    await log_audit_event(
        tenant_id=tenant_id,
        operation="background_job_enqueued",
        entity_type="background_job",
        entity_id=job_id,
        payload={"job_type": "example.echo", "user_id": user_id},
    )
    return JobResponse(id=job_id, stream=BACKGROUND_JOB_STREAM, status="queued")
