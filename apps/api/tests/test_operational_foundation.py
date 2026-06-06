"""Operational foundation tests that do not require external services."""

import json
import logging

import pytest
from httpx import ASGITransport, AsyncClient

from main import app
from utils.logging import JsonFormatter, reset_request_id, set_request_id


def test_json_logging_includes_request_id():
    """Structured logs should include request id context."""
    token = set_request_id("req_test")
    try:
        record = logging.LogRecord("test", logging.INFO, __file__, 1, "hello", (), None)
        payload = json.loads(JsonFormatter().format(record))
    finally:
        reset_request_id(token)

    assert payload["level"] == "INFO"
    assert payload["logger"] == "test"
    assert payload["message"] == "hello"
    assert payload["request_id"] == "req_test"


@pytest.mark.asyncio
async def test_request_id_header_is_returned():
    """Requests should receive a stable X-Request-ID response header."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/live", headers={"X-Request-ID": "req_123"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "req_123"


@pytest.mark.asyncio
async def test_metrics_endpoint_exposes_process_metrics():
    """Metrics endpoint should expose Prometheus-style counters."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        await client.get("/live")
        response = await client.get("/metrics")

    assert response.status_code == 200
    assert "meterstack_http_requests_total" in response.text
    assert "meterstack_dependency_up" in response.text


def test_background_job_route_is_registered():
    """Example background job endpoint should be mounted under /v1."""
    paths = {route.path for route in app.routes}

    assert "/v1/jobs/example" in paths
