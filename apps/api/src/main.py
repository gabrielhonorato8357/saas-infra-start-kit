"""MeterStack API entry point."""

import os
from contextlib import asynccontextmanager
from urllib.parse import urlparse

import redis.asyncio as redis
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse

from adapters.mongodb import MongoDBAdapter
from adapters.redis_queue import RedisQueueAdapter
from api.errors import http_exception_handler
from api.middleware.rate_limit import RateLimitMiddleware
from api.middleware.request_id import RequestIDMiddleware
from api.routes import (
    analytics,
    api_keys,
    auth,
    balance,
    budgets,
    config_plans,
    config_reload,
    customers,
    entitlements,
    events,
    invoices,
    jobs,
    organizations,
    plans,
    providers,
    replay,
    tenants,
    webhooks,
)
from utils.logging import setup_logging

setup_logging(os.getenv("LOG_LEVEL", "INFO"))

_db: MongoDBAdapter | None = None


async def _dependency_status(app: FastAPI) -> dict[str, bool]:
    """Return readiness status for external dependencies."""
    database_ok = bool(_db and await _db.health_check())

    redis_ok = False
    redis_client = getattr(app.state, "redis", None)
    if redis_client:
        try:
            redis_ok = bool(await redis_client.ping())
        except Exception:
            redis_ok = False

    return {"database": database_ok, "redis": redis_ok}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize MongoDB and Redis queue on startup."""
    global _db
    uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/meterstack")
    parsed = urlparse(uri)
    db_name = (parsed.path or "/meterstack").strip("/") or "meterstack"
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
    title="MeterStack API",
    description="Usage-based billing engine for LLM and SaaS products",
    version="0.1.0",
    lifespan=lifespan,
)
app.state.metrics = {
    "requests_total": 0,
    "responses_total": {},
    "errors_total": 0,
}

rate_limit_rpm = int(os.getenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "1000"))
app.add_middleware(RateLimitMiddleware, requests_per_minute=rate_limit_rpm)
app.add_middleware(RequestIDMiddleware)
app.add_exception_handler(HTTPException, http_exception_handler)

app.include_router(analytics.router, prefix="/v1")
app.include_router(auth.router, prefix="/v1")
app.include_router(organizations.router, prefix="/v1")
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
app.include_router(jobs.router, prefix="/v1")


@app.get("/health")
async def health():
    """Compatibility health check endpoint."""
    checks = await _dependency_status(app)
    status = "ok" if all(checks.values()) else "degraded"
    return {"status": status, "checks": checks}


@app.get("/live")
async def live():
    """Liveness probe: the process is running and can serve requests."""
    return {"status": "ok"}


@app.get("/ready")
async def ready():
    """Readiness probe: dependencies needed to serve traffic are reachable."""
    checks = await _dependency_status(app)
    status = "ok" if all(checks.values()) else "degraded"
    response_code = 200 if status == "ok" else 503
    return JSONResponse(status_code=response_code, content={"status": status, "checks": checks})


@app.get("/metrics", response_class=PlainTextResponse)
async def metrics():
    """Prometheus-style process metrics endpoint."""
    checks = await _dependency_status(app)
    stored_metrics = getattr(app.state, "metrics", {})
    responses_total = stored_metrics.get("responses_total", {})
    lines = [
        "# HELP meterstack_http_requests_total Total HTTP requests seen by this process.",
        "# TYPE meterstack_http_requests_total counter",
        f"meterstack_http_requests_total {stored_metrics.get('requests_total', 0)}",
        "# HELP meterstack_http_request_errors_total Total unhandled HTTP request errors.",
        "# TYPE meterstack_http_request_errors_total counter",
        f"meterstack_http_request_errors_total {stored_metrics.get('errors_total', 0)}",
        "# HELP meterstack_dependency_up Dependency health status.",
        "# TYPE meterstack_dependency_up gauge",
        f"meterstack_dependency_up{{dependency=\"database\"}} {int(checks['database'])}",
        f"meterstack_dependency_up{{dependency=\"redis\"}} {int(checks['redis'])}",
        "# HELP meterstack_http_responses_total HTTP responses by status code.",
        "# TYPE meterstack_http_responses_total counter",
    ]
    for status_code, count in sorted(responses_total.items()):
        lines.append(f"meterstack_http_responses_total{{status_code=\"{status_code}\"}} {count}")
    return "\n".join(lines) + "\n"
