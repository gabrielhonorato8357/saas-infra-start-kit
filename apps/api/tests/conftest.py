"""Pytest fixtures for integration tests."""

import os
import sys
from pathlib import Path

import pytest
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient

# Ensure workers can be imported (for drain_queue)
_workers_src = Path(__file__).resolve().parent.parent.parent / "workers" / "src"
if _workers_src.exists():
    sys.path.insert(0, str(_workers_src))

# Project root for CONFIG_PATH
_project_root = Path(__file__).resolve().parent.parent.parent.parent


@pytest.fixture(scope="session")
def test_env():
    """Set test environment variables before importing app."""
    os.environ.setdefault("MONGODB_URI", "mongodb://localhost:27018/meterstack_test")
    os.environ.setdefault("REDIS_URL", "redis://localhost:6379/1")
    os.environ.setdefault("CONFIG_PATH", str(_project_root / "config"))


@pytest.fixture
async def app(test_env):
    """Create FastAPI app (import after env is set)."""
    from main import app
    return app


@pytest.fixture
async def client(app):
    """Create async HTTP client for the app (with lifespan)."""
    async with LifespanManager(app):
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as ac:
            yield ac


@pytest.fixture
async def drain_queue(app):
    """Drain usage events from Redis queue (process with worker logic)."""
    import redis.asyncio as redis
    from workers.ingestion_worker import BATCH_SIZE, process_event

    stream = "meterstack:usage_events"
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/1")

    async def _drain(max_iters: int = 10) -> int:
        r = redis.from_url(redis_url, decode_responses=True)
        last_id = "0"
        processed = 0
        for _ in range(max_iters):
            result = await r.xread({stream: last_id}, count=BATCH_SIZE, block=500)
            if not result:
                break
            for _stream_name, messages in result:
                for msg_id, fields in messages:
                    last_id = msg_id
                    if isinstance(fields, dict):
                        data = fields
                    else:
                        data = dict(zip(fields[::2], fields[1::2]))
                    await process_event(msg_id, data, r)
                    await r.xdel(stream, msg_id)
                    processed += 1
        await r.aclose()
        return processed

    return _drain
