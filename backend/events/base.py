from __future__ import annotations

from abc import ABC, abstractmethod

from backend.models import StoredEvent


class EventPublisher(ABC):
    backend_name: str

    @abstractmethod
    async def publish(self, event: StoredEvent) -> None:
        raise NotImplementedError

