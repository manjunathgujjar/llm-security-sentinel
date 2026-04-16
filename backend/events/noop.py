from __future__ import annotations

from backend.events.base import EventPublisher
from backend.models import StoredEvent


class NoopEventPublisher(EventPublisher):
    backend_name = "memory"

    async def publish(self, event: StoredEvent) -> None:
        return None

