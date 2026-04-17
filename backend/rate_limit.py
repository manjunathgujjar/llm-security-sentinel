from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from threading import Lock


class DailyAssessmentRateLimiter:
    def __init__(self, limit_per_key: int) -> None:
        self._limit_per_key = limit_per_key
        self._lock = Lock()
        self._counts: dict[tuple[str, str], int] = defaultdict(int)

    def consume(self, api_key: str) -> bool:
        if self._limit_per_key <= 0:
            return True
        current_day = datetime.now(timezone.utc).date().isoformat()
        key = (current_day, api_key)
        with self._lock:
            self._prune(current_day)
            if self._counts[key] >= self._limit_per_key:
                return False
            self._counts[key] += 1
            return True

    def _prune(self, current_day: str) -> None:
        stale = [key for key in self._counts if key[0] != current_day]
        for key in stale:
            self._counts.pop(key, None)
