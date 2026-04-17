from __future__ import annotations

import json

from backend.models import Assessment, EvidenceEnvelope, Finding, StoredEvent
from backend.stores.base import AssessmentStore


class PostgresAssessmentStore(AssessmentStore):
    def __init__(self, dsn: str) -> None:
        try:
            import psycopg
        except ModuleNotFoundError as exc:
            raise RuntimeError("psycopg is required for the postgres store backend") from exc
        self._psycopg = psycopg
        self._connection = psycopg.connect(dsn, autocommit=True)
        self.initialize()

    def initialize(self) -> None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS assessments (
                    id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL,
                    raw_json JSONB NOT NULL
                );
                CREATE TABLE IF NOT EXISTS findings (
                    id TEXT PRIMARY KEY,
                    assessment_id TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    raw_json JSONB NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    sequence BIGSERIAL PRIMARY KEY,
                    assessment_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL,
                    payload_json JSONB NOT NULL
                );
                CREATE TABLE IF NOT EXISTS evidence (
                    assessment_id TEXT PRIMARY KEY,
                    raw_json JSONB NOT NULL
                );
                CREATE TABLE IF NOT EXISTS reports (
                    assessment_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    content BYTEA NOT NULL,
                    PRIMARY KEY (assessment_id, kind)
                );
                """
            )

    def create_assessment(self, assessment: Assessment) -> None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO assessments (id, status, created_at, raw_json)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET status = EXCLUDED.status, raw_json = EXCLUDED.raw_json
                """,
                (assessment.assessment_id, assessment.status, assessment.created_at, json.dumps(assessment.model_dump(mode="json"))),
            )

    def update_assessment(self, assessment: Assessment) -> None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                "UPDATE assessments SET status = %s, raw_json = %s WHERE id = %s",
                (assessment.status, json.dumps(assessment.model_dump(mode="json")), assessment.assessment_id),
            )

    def get_assessment(self, assessment_id: str) -> Assessment | None:
        with self._connection.cursor() as cursor:
            cursor.execute("SELECT raw_json FROM assessments WHERE id = %s", (assessment_id,))
            row = cursor.fetchone()
        if row is None:
            return None
        return Assessment.model_validate(row[0])

    def list_assessments(self) -> list[Assessment]:
        with self._connection.cursor() as cursor:
            cursor.execute("SELECT raw_json FROM assessments ORDER BY created_at DESC")
            rows = cursor.fetchall()
        return [Assessment.model_validate(row[0]) for row in rows]

    def save_finding(self, finding: Finding) -> None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO findings (id, assessment_id, severity, raw_json)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET severity = EXCLUDED.severity, raw_json = EXCLUDED.raw_json
                """,
                (finding.finding_id, finding.assessment_id, finding.severity, json.dumps(finding.model_dump(mode="json"))),
            )

    def get_finding(self, finding_id: str) -> Finding | None:
        with self._connection.cursor() as cursor:
            cursor.execute("SELECT raw_json FROM findings WHERE id = %s", (finding_id,))
            row = cursor.fetchone()
        if row is None:
            return None
        return Finding.model_validate(row[0])

    def append_event(self, event: StoredEvent) -> int:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO events (assessment_id, event_type, created_at, payload_json)
                VALUES (%s, %s, %s, %s)
                RETURNING sequence
                """,
                (event.assessment_id, event.event_type, event.created_at, json.dumps(event.payload)),
            )
            row = cursor.fetchone()
        return int(row[0])

    def list_events(self, assessment_id: str, after_sequence: int = 0) -> list[StoredEvent]:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT sequence, assessment_id, event_type, created_at, payload_json
                FROM events
                WHERE assessment_id = %s AND sequence > %s
                ORDER BY sequence ASC
                """,
                (assessment_id, after_sequence),
            )
            rows = cursor.fetchall()
        return [
            StoredEvent.model_validate(
                {
                    "sequence": row[0],
                    "assessment_id": row[1],
                    "event_type": row[2],
                    "created_at": row[3],
                    "payload": row[4],
                }
            )
            for row in rows
        ]

    def save_evidence(self, envelope: EvidenceEnvelope) -> None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO evidence (assessment_id, raw_json)
                VALUES (%s, %s)
                ON CONFLICT (assessment_id) DO UPDATE SET raw_json = EXCLUDED.raw_json
                """,
                (envelope.assessment_id, json.dumps(envelope.model_dump(mode="json"))),
            )

    def get_evidence(self, assessment_id: str) -> EvidenceEnvelope | None:
        with self._connection.cursor() as cursor:
            cursor.execute("SELECT raw_json FROM evidence WHERE assessment_id = %s", (assessment_id,))
            row = cursor.fetchone()
        if row is None:
            return None
        return EvidenceEnvelope.model_validate(row[0])

    def save_report_bytes(self, assessment_id: str, kind: str, content: bytes) -> None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO reports (assessment_id, kind, content)
                VALUES (%s, %s, %s)
                ON CONFLICT (assessment_id, kind) DO UPDATE SET content = EXCLUDED.content
                """,
                (assessment_id, kind, content),
            )

    def get_report_bytes(self, assessment_id: str, kind: str) -> bytes | None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                "SELECT content FROM reports WHERE assessment_id = %s AND kind = %s",
                (assessment_id, kind),
            )
            row = cursor.fetchone()
        if row is None:
            return None
        return bytes(row[0])

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None
