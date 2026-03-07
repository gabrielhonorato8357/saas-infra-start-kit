"""TokenToll API entry point."""

import os
from contextlib import asynccontextmanager
from urllib.parse import urlparse

import redis.asyncio as redis
from fastapi import FastAPI, HTTPException

from adapters.mongodb import MongoDBAdapter
from adapters.redis_queue import RedisQueueAdapter
from api.middleware.rate_limit import RateLimitMiddleware
from api.errors import http_exception_handler
from api.routes import (
    analytics,
    api_keys,
    balance,
    budgets,
    config_plans,
    config_reload,
    customers,
    events,
    entitlements,
    invoices,
    plans,
    providers,
    replay,
    tenants,
    webhooks,
)
from utils.logging import setup_logging

setup_logging(os.getenv("LOG_LEVEL", "INFO"))

_db: MongoDBAdapter | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize MongoDB and Redis queue on startup."""
    global _db
    uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/tokentoll")
    parsed = urlparse(uri)
    db_name = (parsed.path or "/tokentoll").strip("/") or "tokentoll"
    _db = MongoDBAdapter(uri=uri, db_name=db_name)
    await _db.init()

    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    app.state.queue = RedisQueueAdapter(url=redis_url)
    app.state.redis = redis.from_url(redis_url, decode_responses=True)

    yield
    if hasattr(app.state, "redis") and app.state.redis:
        await app.state.redis.aclose()
    _db = None


app = FastAPI(
    title="TokenToll API",
    description="Usage-based billing engine for LLM and SaaS products",
    version="0.1.0",
    lifespan=lifespan,
)

rate_limit_rpm = int(os.getenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "1000"))
app.add_middleware(RateLimitMiddleware, requests_per_minute=rate_limit_rpm)
app.add_exception_handler(HTTPException, http_exception_handler)

app.include_router(analytics.router, prefix="/v1")
app.include_router(tenants.router, prefix="/v1")
app.include_router(config_plans.router, prefix="/v1")
app.include_router(config_reload.router, prefix="/v1")
app.include_router(replay.router, prefix="/v1")
app.include_router(providers.router, prefix="/v1")
app.include_router(api_keys.router, prefix="/v1")
app.include_router(plans.router, prefix="/v1")
app.include_router(customers.router, prefix="/v1")
app.include_router(budgets.router, prefix="/v1")
app.include_router(balance.router, prefix="/v1")
app.include_router(entitlements.router, prefix="/v1")
app.include_router(events.router, prefix="/v1")
app.include_router(invoices.router, prefix="/v1")
app.include_router(webhooks.router, prefix="/v1")


@app.get("/health")
async def health():
    """Health check endpoint."""
    if _db and await _db.health_check():
        return {"status": "ok"}
    return {"status": "degraded", "database": "unreachable"}
