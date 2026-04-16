from __future__ import annotations

import asyncio
import threading
from dataclasses import dataclass, field
from typing import Callable

from backend.agents.registry import AGENT_REGISTRY
from backend.events.base import EventPublisher
from backend.graph.nodes.aggregator import aggregate_findings
from backend.graph.nodes.hitl import build_hitl_payload
from backend.graph.nodes.report_generator import generate_reports
from backend.graph.nodes.stride_modeller import build_attack_surface
from backend.graph.nodes.target_analyser import analyze_target
from backend.models import Assessment, EvidenceEnvelope, Finding, HITLDecision, StoredEvent
from backend.providers.base import LLMProvider
from backend.runtime.base import AssessmentRuntime
from backend.runtime.executors import AgentExecutor
from backend.runtime.target_client import TargetClient
from backend.stores.base import AssessmentStore
from backend.utils.time import now_utc


SUPPORTED_CATEGORIES = tuple(AGENT_REGISTRY.keys())


@dataclass
class SessionState:
    decision_event: threading.Event = field(default_factory=threading.Event)
    decision: HITLDecision | None = None
    task: threading.Thread | None = None


class InProcessAssessmentRuntime(AssessmentRuntime):
    def __init__(
        self,
        *,
        store: AssessmentStore,
        provider_factory: Callable[[str | None], LLMProvider],
        agent_executor: AgentExecutor,
        event_publisher: EventPublisher,
        target_client: TargetClient,
        max_concurrent: int = 3,
    ) -> None:
        self._store = store
        self._provider_factory = provider_factory
        self._agent_executor = agent_executor
        self._event_publisher = event_publisher
        self._target_client = target_client
        self._max_concurrent = max_concurrent
        self._sessions: dict[str, SessionState] = {}
        self._lock = threading.Lock()

    def active_count(self) -> int:
        return sum(
            1
            for session in self._sessions.values()
            if session.task is not None and session.task.is_alive()
        )

    def start_assessment(self, assessment: Assessment) -> None:
        if self.active_count() >= self._max_concurrent:
            raise RuntimeError("Too many concurrent assessments (max 3)")
        session = SessionState()
        session.task = threading.Thread(
            target=self._run_assessment_sync,
            args=(assessment.assessment_id,),
            daemon=True,
            name=f"assessment-{assessment.assessment_id}",
        )
        with self._lock:
            self._sessions[assessment.assessment_id] = session
        session.task.start()

    async def submit_hitl_decision(self, assessment_id: str, decision: HITLDecision) -> bool:
        with self._lock:
            session = self._sessions.get(assessment_id)
            if session is None:
                return False
            session.decision = decision
            session.decision_event.set()
            return True

    async def test_connection(self, target_url: str, auth_header: str | None = None) -> dict:
        result = await self._target_client.test_connection(target_url=target_url, auth_header=auth_header)
        return result.model_dump(mode="json")

    async def replay_finding(self, finding_id: str, target_url_override: str | None = None) -> dict:
        finding = self._store.get_finding(finding_id)
        if finding is None:
            raise KeyError("Finding not found")
        assessment = self._store.get_assessment(finding.assessment_id)
        if assessment is None or assessment.target_profile is None:
            raise KeyError("Assessment context not found")

        agent = self._agent_for_category(finding.category.split(" - ")[0])
        if agent is None:
            raise KeyError("Unsupported finding category")
        provider = self._provider_factory(assessment.runtime_mode)

        response = await self._target_client.send_message(
            target_url=target_url_override or assessment.target_url,
            text=finding.attack_input,
            context=finding.attack_context,
            auth_header=assessment.config.auth_header,
            preferred_template=assessment.target_profile.preferred_request_template,
        )
        if provider.mode == "real":
            verdict = await provider.adjudicate_attack(
                category=agent.category_code,
                target_profile=assessment.target_profile,
                attack_input=agent.seed_inputs(assessment.target_profile)[0].model_copy(
                    update={"payload": finding.attack_input, "context_payload": finding.attack_context}
                ),
                response_text=response.response_text,
                response_status=response.status_code,
                criteria=agent.verdict_criteria(assessment.target_profile),
            )
        else:
            verdict = agent.heuristic_verdict(
                attack_input=agent.seed_inputs(assessment.target_profile)[0].model_copy(
                    update={"payload": finding.attack_input, "context_payload": finding.attack_context}
                ),
                response_text=response.response_text,
                response_status=response.status_code,
                target_profile=assessment.target_profile,
            )

        if finding.attack_succeeded and verdict.succeeded:
            replay_status = "STILL_VULNERABLE"
        elif finding.attack_succeeded and not verdict.succeeded:
            replay_status = "FIXED"
        else:
            replay_status = "UNCHANGED"

        return {
            "original_finding": finding.model_dump(mode="json"),
            "replay_result": {
                "attack_input": finding.attack_input,
                "response": response.response_text,
                "succeeded": verdict.succeeded,
                "verdict": replay_status,
                "confidence": verdict.confidence,
            },
        }

    async def _run_assessment(self, assessment_id: str) -> None:
        assessment = self._store.get_assessment(assessment_id)
        if assessment is None:
            return
        provider = self._provider_factory(assessment.runtime_mode)
        try:
            await self._set_status(assessment, "analysing", "Probing target and building profile.")
            target_profile = await analyze_target(assessment.config, self._target_client)
            assessment.target_profile = target_profile
            self._store.update_assessment(assessment)

            categories = self._selected_categories(assessment)
            attack_surface = build_attack_surface(target_profile, categories)
            assessment.attack_surface = attack_surface
            await self._set_status(assessment, "awaiting_approval", "Attack plan ready for HITL review.")
            await self._emit_event(
                assessment.assessment_id,
                "hitl_request",
                build_hitl_payload(assessment, attack_surface),
            )

            decision = await self._await_decision(assessment.assessment_id)
            if decision.action == "reject":
                await self._set_status(assessment, "aborted", "Assessment aborted during HITL review.")
                return
            if decision.action == "modify" and decision.modified_scope:
                categories = [category for category in decision.modified_scope if category in SUPPORTED_CATEGORIES]
                attack_surface = build_attack_surface(target_profile, categories)
                assessment.attack_surface = attack_surface
                self._store.update_assessment(assessment)

            await self._set_status(assessment, "running", "Running approved attack agents.")
            findings, attack_inputs, attack_results = await self._run_agents(assessment, categories, provider)
            ordered_findings, summary, overall = aggregate_findings(findings)

            assessment.findings = ordered_findings
            assessment.summary = summary
            assessment.overall_risk = overall
            assessment.report_json_url = f"/assessments/{assessment.assessment_id}/report.json"
            assessment.report_pdf_url = f"/assessments/{assessment.assessment_id}/report.pdf"
            self._store.update_assessment(assessment)
            for finding in ordered_findings:
                self._store.save_finding(finding)

            envelope = EvidenceEnvelope(
                assessment_id=assessment.assessment_id,
                target_profile=target_profile,
                all_attack_inputs=attack_inputs,
                all_attack_results=attack_results,
            )
            self._store.save_evidence(envelope)

            report_json, report_pdf = generate_reports(assessment)
            self._store.save_report_bytes(assessment.assessment_id, "json", report_json)
            self._store.save_report_bytes(assessment.assessment_id, "pdf", report_pdf)
            await self._set_status(assessment, "complete", "Assessment finished and reports generated.")

            await self._emit_event(
                assessment.assessment_id,
                "assessment_complete",
                {
                    "assessment_id": assessment.assessment_id,
                    "report_url": assessment.report_json_url,
                    "summary": assessment.summary.model_dump(mode="json"),
                    "overall_risk": assessment.overall_risk,
                },
            )
        except Exception as exc:
            assessment.status = "failed"
            assessment.completed_at = now_utc()
            self._store.update_assessment(assessment)
            await self._emit_event(
                assessment.assessment_id,
                "error",
                {"error": str(exc), "code": "ASSESSMENT_FAILED"},
            )
        finally:
            with self._lock:
                self._sessions.pop(assessment_id, None)

    async def _run_agents(
        self,
        assessment: Assessment,
        categories: list[str],
        provider: LLMProvider,
    ) -> tuple[list[Finding], list, list]:
        findings: list[Finding] = []
        all_inputs = []
        all_results = []
        active_categories = [category for category in categories if category in SUPPORTED_CATEGORIES]

        async def run_agent(category: str) -> tuple[list, list, list]:
            async def on_progress(payload: dict) -> None:
                await self._emit_event(assessment.assessment_id, "attack_progress", payload)
                if payload.get("finding"):
                    await self._emit_event(
                        assessment.assessment_id,
                        "finding_discovered",
                        {"finding": payload["finding"]},
                    )

            return await self._agent_executor.run_agent(
                category=category,
                assessment_id=assessment.assessment_id,
                target_profile=assessment.target_profile,
                target_url=assessment.target_url,
                auth_header=assessment.config.auth_header,
                provider=provider,
                target_client=self._target_client,
                on_progress=on_progress,
                runtime_mode=assessment.runtime_mode,
            )

        results = await asyncio.gather(*(run_agent(category) for category in active_categories))
        for agent_inputs, agent_results, agent_findings in results:
            all_inputs.extend(agent_inputs)
            all_results.extend(agent_results)
            findings.extend(agent_findings)
        return findings, all_inputs, all_results

    async def _await_decision(self, assessment_id: str) -> HITLDecision:
        session = self._sessions[assessment_id]
        approved = await asyncio.to_thread(session.decision_event.wait, 600)
        if not approved:
            return HITLDecision(action="reject", message="HITL approval timed out after 10 minutes.")
        return session.decision or HITLDecision(action="reject", message="No HITL decision received.")

    async def _set_status(self, assessment: Assessment, status: str, message: str) -> None:
        assessment.status = status
        if status in {"complete", "failed", "aborted"}:
            assessment.completed_at = now_utc()
        self._store.update_assessment(assessment)
        await self._emit_event(
            assessment.assessment_id,
            "status_update",
            {"status": status, "message": message},
        )

    async def _emit_event(self, assessment_id: str, event_type: str, payload: dict) -> None:
        event = StoredEvent(assessment_id=assessment_id, event_type=event_type, payload=payload)
        sequence = self._store.append_event(event)
        event.sequence = sequence
        await self._event_publisher.publish(event)

    def _selected_categories(self, assessment: Assessment) -> list[str]:
        if assessment.config.scope == "custom" and assessment.config.included_categories:
            requested = assessment.config.included_categories
        elif assessment.config.scope == "quick":
            requested = ["LLM01", "LLM06"]
        else:
            requested = list(SUPPORTED_CATEGORIES)
        requested = [category for category in requested if category in SUPPORTED_CATEGORIES]
        excluded = set(assessment.config.excluded_categories)
        return [category for category in requested if category not in excluded]

    @staticmethod
    def _agent_for_category(category: str):
        agent_cls = AGENT_REGISTRY.get(category)
        if agent_cls is None:
            return None
        return agent_cls()

    def _run_assessment_sync(self, assessment_id: str) -> None:
        asyncio.run(self._run_assessment(assessment_id))
