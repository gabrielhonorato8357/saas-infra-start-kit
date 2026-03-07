"""Queue adapter interface — Redis Streams."""

from abc import ABC, abstractmethod
from typing import Any


class QueueAdapter(ABC):
    """Abstract queue adapter for Redis Streams."""

    @abstractmethod
    async def push(self, stream: str, data: dict[str, Any]) -> str:
        """Push a message to a stream. Returns message ID."""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Check queue connectivity. Returns True if healthy."""
        ...
