from __future__ import annotations

from backend.config import settings
from backend.events.base import EventPublisher
from backend.events.noop import NoopEventPublisher
from backend.events.redis import RedisEventPublisher


def build_event_publisher() -> EventPublisher:
    if settings.event_backend == "redis":
        if not settings.redis_url:
            raise RuntimeError("REDIS_URL is required when SENTINEL_EVENT_BACKEND=redis")
        return RedisEventPublisher(settings.redis_url, settings.redis_channel)
    return NoopEventPublisher()

