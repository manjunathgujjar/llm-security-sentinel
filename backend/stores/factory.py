from __future__ import annotations

from backend.config import settings
from backend.stores.base import AssessmentStore
from backend.stores.postgres import PostgresAssessmentStore
from backend.stores.sqlite import SQLiteAssessmentStore


def build_store() -> AssessmentStore:
    if settings.store_backend == "postgres":
        if not settings.database_url:
            raise RuntimeError("DATABASE_URL is required when SENTINEL_STORE_BACKEND=postgres")
        return PostgresAssessmentStore(settings.database_url)
    return SQLiteAssessmentStore(settings.sqlite_path)

