from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from backend.models import EventBackend, ExecutionBackend, StoreBackend


def _env(*names: str, default: str = "") -> str:
    for name in names:
        value = os.getenv(name)
        if value is not None and value.strip() != "":
            return value.strip()
    return default


def _env_list(*names: str, default: str) -> tuple[str, ...]:
    raw = _env(*names, default=default)
    return tuple(item.strip() for item in raw.split(",") if item.strip())


@dataclass(frozen=True)
class Settings:
    api_key: str = _env("SENTINEL_API_KEY", "API_KEY", default="change-me")
    sqlite_path: Path = Path(_env("SENTINEL_SQLITE_PATH", default=".data/sentinel.db"))
    store_backend: StoreBackend = _env("SENTINEL_STORE_BACKEND", default="sqlite").lower() or "sqlite"
    database_url: str | None = _env("DATABASE_URL") or None
    event_backend: EventBackend = _env("SENTINEL_EVENT_BACKEND", default="memory").lower() or "memory"
    redis_url: str | None = _env("REDIS_URL") or None
    redis_channel: str = _env("SENTINEL_REDIS_CHANNEL", default="sentinel:events")
    execution_backend: ExecutionBackend = _env("SENTINEL_EXECUTION_BACKEND", default="local").lower() or "local"
    runner_url: str = _env("SENTINEL_RUNNER_URL", default="http://127.0.0.1:8100")
    runtime_mode: str = _env("SENTINEL_RUNTIME_MODE", "PROVIDER_MODE", default="stub").lower() or "stub"
    openai_api_key: str | None = _env("SENTINEL_OPENAI_API_KEY", "OPENAI_API_KEY") or None
    openai_base_url: str = _env("SENTINEL_OPENAI_BASE_URL", default="https://api.openai.com/v1")
    generation_model: str = _env("SENTINEL_GENERATION_MODEL", default="gpt-4o-mini")
    verdict_model: str = _env("SENTINEL_VERDICT_MODEL", default="gpt-4o-mini")
    langfuse_public_key: str | None = _env("LANGFUSE_PUBLIC_KEY") or None
    langfuse_secret_key: str | None = _env("LANGFUSE_SECRET_KEY") or None
    langfuse_host: str = _env("LANGFUSE_HOST", default="https://cloud.langfuse.com")
    allowed_origins: tuple[str, ...] = _env_list("SENTINEL_ALLOWED_ORIGINS", "ALLOWED_ORIGINS", default="http://localhost:3000")
    daily_assessment_limit: int = int(_env("SENTINEL_DAILY_ASSESSMENT_LIMIT", default="10"))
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
