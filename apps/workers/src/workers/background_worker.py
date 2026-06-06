"""Generic background job worker."""

import asyncio
import json
import os

import redis.asyncio as redis

from workers.logging import get_logger, setup_logging

STREAM = "meterstack:background_jobs"
BATCH_SIZE = 100
BLOCK_MS = 5000

logger = get_logger(__name__)


async def process_background_job(msg_id: str, data: dict) -> bool:
    """Process a single background job."""
    job_type = data.get("job_type")
    job_id = data.get("job_id")
    payload_raw = data.get("payload") or "{}"
    try:
        payload = json.loads(payload_raw)
    except json.JSONDecodeError:
        payload = {}

    if job_type == "example.echo":
        logger.info(
            "Processed example background job",
            extra={
                "job_id": job_id,
                "job_type": job_type,
                "message": payload.get("message"),
            },
        )
        return True

    logger.warning(
        "Unknown background job type",
        extra={"job_id": job_id, "job_type": job_type},
    )
    return True


async def run_background_worker():
    """Main worker loop: consume generic background jobs from Redis Streams."""
    setup_logging(os.getenv("LOG_LEVEL", "INFO"))
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    client = redis.from_url(redis_url, decode_responses=True)
    last_id = "0"

    while True:
        try:
            result = await client.xread({STREAM: last_id}, count=BATCH_SIZE, block=BLOCK_MS)
            if not result:
                continue
            for _stream_name, messages in result:
                for msg_id, fields in messages:
                    last_id = msg_id
                    data = fields if isinstance(fields, dict) else dict(zip(fields[::2], fields[1::2]))
                    success = await process_background_job(msg_id, data)
                    if success:
                        await client.xdel(STREAM, msg_id)
        except Exception:
            logger.exception("Background worker error")
            await asyncio.sleep(5)
