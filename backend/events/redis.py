from __future__ import annotations

import json

from backend.events.base import EventPublisher
from backend.models import StoredEvent


class RedisEventPublisher(EventPublisher):
    backend_name = "redis"

    def __init__(self, url: str, channel: str) -> None:
        try:
            import redis
        except ModuleNotFoundError as exc:
            raise RuntimeError("redis is required for the redis event backend") from exc
        self._client = redis.Redis.from_url(url)
        self._channel = channel

    async def publish(self, event: StoredEvent) -> None:
        self._client.publish(
            self._channel,
            json.dumps(
                {
                    "sequence": event.sequence,
                    "assessment_id": event.assessment_id,
                    "event_type": event.event_type,
                    "created_at": event.created_at.isoformat(),
                    "payload": event.payload,
                }
            ),
        )

