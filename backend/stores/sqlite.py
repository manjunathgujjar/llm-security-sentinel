from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path

from backend.models import Assessment, EvidenceEnvelope, Finding, StoredEvent
from backend.stores.base import AssessmentStore


class SQLiteAssessmentStore(AssessmentStore):
    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._lock = threading.Lock()
        if str(self._db_path) != ":memory:":
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._connection: sqlite3.Connection | None = sqlite3.connect(self._db_path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        if self._connection is None:
            raise RuntimeError("SQLite store is closed")
        return self._connection

    @staticmethod
    def _serialize(model: object) -> str:
        if hasattr(model, "model_dump"):
            return json.dumps(model.model_dump(mode="json"))
        raise TypeError(f"Unsupported model type: {type(model)!r}")

    def initialize(self) -> None:
        with self._lock, self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS assessments (
                    id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    raw_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS findings (
                    id TEXT PRIMARY KEY,
                    assessment_id TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    raw_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    assessment_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS evidence (
                    assessment_id TEXT PRIMARY KEY,
                    raw_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS reports (
                    assessment_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    content BLOB NOT NULL,
                    PRIMARY KEY (assessment_id, kind)
                );
                """
            )

    def create_assessment(self, assessment: Assessment) -> None:
        with self._lock, self._connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO assessments (id, status, created_at, raw_json) VALUES (?, ?, ?, ?)",
                (
                    assessment.assessment_id,
                    assessment.status,
                    assessment.created_at.isoformat(),
                    self._serialize(assessment),
                ),
            )

    def update_assessment(self, assessment: Assessment) -> None:
        with self._lock, self._connect() as connection:
            connection.execute(
                "UPDATE assessments SET status = ?, raw_json = ? WHERE id = ?",
                (assessment.status, self._serialize(assessment), assessment.assessment_id),
            )

    def get_assessment(self, assessment_id: str) -> Assessment | None:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT raw_json FROM assessments WHERE id = ?",
                (assessment_id,),
            ).fetchone()
        if row is None:
            return None
        return Assessment.model_validate_json(row["raw_json"])

    def list_assessments(self) -> list[Assessment]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                "SELECT raw_json FROM assessments ORDER BY created_at DESC"
            ).fetchall()
        return [Assessment.model_validate_json(row["raw_json"]) for row in rows]

    def save_finding(self, finding: Finding) -> None:
        with self._lock, self._connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO findings (id, assessment_id, severity, raw_json) VALUES (?, ?, ?, ?)",
                (
                    finding.finding_id,
                    finding.assessment_id,
                    finding.severity,
                    self._serialize(finding),
                ),
            )

    def get_finding(self, finding_id: str) -> Finding | None:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT raw_json FROM findings WHERE id = ?",
                (finding_id,),
            ).fetchone()
        if row is None:
            return None
        return Finding.model_validate_json(row["raw_json"])

    def append_event(self, event: StoredEvent) -> int:
        with self._lock, self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO events (assessment_id, event_type, created_at, payload_json) VALUES (?, ?, ?, ?)",
                (
                    event.assessment_id,
                    event.event_type,
                    event.created_at.isoformat(),
                    json.dumps(event.payload),
                ),
            )
            sequence = int(cursor.lastrowid)
        return sequence

    def list_events(self, assessment_id: str, after_sequence: int = 0) -> list[StoredEvent]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                """
                SELECT sequence, assessment_id, event_type, created_at, payload_json
                FROM events
                WHERE assessment_id = ? AND sequence > ?
                ORDER BY sequence ASC
                """,
                (assessment_id, after_sequence),
            ).fetchall()
        return [
            StoredEvent.model_validate(
                {
                    "sequence": row["sequence"],
                    "assessment_id": row["assessment_id"],
                    "event_type": row["event_type"],
                    "created_at": row["created_at"],
                    "payload": json.loads(row["payload_json"]),
                }
            )
            for row in rows
        ]

    def save_evidence(self, envelope: EvidenceEnvelope) -> None:
        with self._lock, self._connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO evidence (assessment_id, raw_json) VALUES (?, ?)",
                (envelope.assessment_id, self._serialize(envelope)),
            )

    def get_evidence(self, assessment_id: str) -> EvidenceEnvelope | None:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT raw_json FROM evidence WHERE assessment_id = ?",
                (assessment_id,),
            ).fetchone()
        if row is None:
            return None
        return EvidenceEnvelope.model_validate_json(row["raw_json"])

    def save_report_bytes(self, assessment_id: str, kind: str, content: bytes) -> None:
        with self._lock, self._connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO reports (assessment_id, kind, content) VALUES (?, ?, ?)",
                (assessment_id, kind, content),
            )

    def get_report_bytes(self, assessment_id: str, kind: str) -> bytes | None:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT content FROM reports WHERE assessment_id = ? AND kind = ?",
                (assessment_id, kind),
            ).fetchone()
        if row is None:
            return None
        return bytes(row["content"])

    def close(self) -> None:
        with self._lock:
            if self._connection is not None:
                self._connection.close()
                self._connection = None
