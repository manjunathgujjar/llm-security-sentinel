from __future__ import annotations

from abc import ABC, abstractmethod

from backend.models import Assessment, HITLDecision


class AssessmentRuntime(ABC):
    @abstractmethod
    def active_count(self) -> int:
        raise NotImplementedError

    @abstractmethod
    def start_assessment(self, assessment: Assessment) -> None:
        raise NotImplementedError

    @abstractmethod
    async def submit_hitl_decision(self, assessment_id: str, decision: HITLDecision) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def test_connection(self, target_url: str, auth_header: str | None = None) -> dict:
        raise NotImplementedError

    @abstractmethod
    async def replay_finding(self, finding_id: str, target_url_override: str | None = None) -> dict:
        raise NotImplementedError
