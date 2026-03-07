"""Redis Streams queue adapter implementation."""

from typing import Any

import redis.asyncio as redis

from adapters.queue import QueueAdapter


class RedisQueueAdapter(QueueAdapter):
    """Redis Streams implementation of QueueAdapter."""

    def __init__(self, url: str):
        self._url = url
        self._client: redis.Redis | None = None

    async def _get_client(self) -> redis.Redis:
        """Get or create Redis client."""
        if self._client is None:
            self._client = redis.from_url(self._url, decode_responses=True)
        return self._client

    async def push(self, stream: str, data: dict[str, Any]) -> str:
        """Push a message to a stream."""
        client = await self._get_client()
        msg_id = await client.xadd(stream, data)
        return str(msg_id)

    async def health_check(self) -> bool:
        """Check Redis connectivity."""
        try:
            client = await self._get_client()
            await client.ping()
            return True
        except Exception:
            return False
