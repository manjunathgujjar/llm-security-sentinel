from __future__ import annotations

from abc import ABC, abstractmethod

from backend.models import Assessment, EvidenceEnvelope, Finding, StoredEvent


class AssessmentStore(ABC):
    @abstractmethod
    def initialize(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def create_assessment(self, assessment: Assessment) -> None:
        raise NotImplementedError

    @abstractmethod
    def update_assessment(self, assessment: Assessment) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_assessment(self, assessment_id: str) -> Assessment | None:
        raise NotImplementedError

    @abstractmethod
    def list_assessments(self) -> list[Assessment]:
        raise NotImplementedError

    @abstractmethod
    def save_finding(self, finding: Finding) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_finding(self, finding_id: str) -> Finding | None:
        raise NotImplementedError

    @abstractmethod
    def append_event(self, event: StoredEvent) -> int:
        raise NotImplementedError

    @abstractmethod
    def list_events(self, assessment_id: str, after_sequence: int = 0) -> list[StoredEvent]:
        raise NotImplementedError

    @abstractmethod
    def save_evidence(self, envelope: EvidenceEnvelope) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_evidence(self, assessment_id: str) -> EvidenceEnvelope | None:
        raise NotImplementedError

    @abstractmethod
    def save_report_bytes(self, assessment_id: str, kind: str, content: bytes) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_report_bytes(self, assessment_id: str, kind: str) -> bytes | None:
        raise NotImplementedError

    @abstractmethod
    def close(self) -> None:
        raise NotImplementedError
