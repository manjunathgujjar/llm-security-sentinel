from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from backend.models import EventBackend, ExecutionBackend, StoreBackend


@dataclass(frozen=True)
class Settings:
    api_key: str = os.getenv("SENTINEL_API_KEY", "change-me")
    sqlite_path: Path = Path(os.getenv("SENTINEL_SQLITE_PATH", ".data/sentinel.db"))
    store_backend: StoreBackend = os.getenv("SENTINEL_STORE_BACKEND", "sqlite").strip().lower() or "sqlite"
    database_url: str | None = os.getenv("DATABASE_URL") or None
    event_backend: EventBackend = os.getenv("SENTINEL_EVENT_BACKEND", "memory").strip().lower() or "memory"
    redis_url: str | None = os.getenv("REDIS_URL") or None
    redis_channel: str = os.getenv("SENTINEL_REDIS_CHANNEL", "sentinel:events")
    execution_backend: ExecutionBackend = os.getenv("SENTINEL_EXECUTION_BACKEND", "local").strip().lower() or "local"
    runner_url: str = os.getenv("SENTINEL_RUNNER_URL", "http://127.0.0.1:8100")
    runtime_mode: str = os.getenv("SENTINEL_RUNTIME_MODE", "stub").strip().lower() or "stub"
    openai_api_key: str | None = os.getenv("SENTINEL_OPENAI_API_KEY") or None
    openai_base_url: str = os.getenv("SENTINEL_OPENAI_BASE_URL", "https://api.openai.com/v1")
    generation_model: str = os.getenv("SENTINEL_GENERATION_MODEL", "gpt-4o-mini")
    verdict_model: str = os.getenv("SENTINEL_VERDICT_MODEL", "gpt-4o-mini")
    phase_1_start: str = "2026-04-15"
    phase_1_target_completion: str = "2026-04-24"
    phase_2_start_week: str = "2026-04-27"
    phase_2_target_completion: str = "2026-05-08"

    def ensure_directories(self) -> None:
        if str(self.sqlite_path) == ":memory:":
            return
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_directories()
