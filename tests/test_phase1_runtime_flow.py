from __future__ import annotations

import asyncio
import time
import unittest
from pathlib import Path

import httpx

from backend.events.noop import NoopEventPublisher
from backend.models import Assessment, AssessmentConfig, HITLDecision
from backend.providers.stub import StubLLMProvider
from backend.runtime.executors import LocalAgentExecutor
from backend.runtime.in_process import InProcessAssessmentRuntime
from backend.runtime.target_client import TargetClient
from backend.stores.sqlite import SQLiteAssessmentStore
from vulnerable_target.app import app as vulnerable_app


class FullRuntimeFlowTests(unittest.TestCase):
    def test_assessment_reaches_hitl_and_completes_with_all_phase_two_categories(self) -> None:
        store = SQLiteAssessmentStore(Path(":memory:"))
        self.addCleanup(store.close)
        target_client = TargetClient(transport=httpx.ASGITransport(app=vulnerable_app))
        runtime = InProcessAssessmentRuntime(
            store=store,
            provider_factory=lambda _mode: StubLLMProvider(),
            agent_executor=LocalAgentExecutor(),
            event_publisher=NoopEventPublisher(),
            target_client=target_client,
        )

        assessment = Assessment(
            target_url="http://testserver/chat",
            target_name="Acme Vulnerable Target",
            config=AssessmentConfig(
                target_url="http://testserver/chat",
                target_name="Acme Vulnerable Target",
                runtime_mode="stub",
            ),
            runtime_mode="stub",
        )
        store.create_assessment(assessment)
        runtime.start_assessment(assessment)

        self._wait_for_status(store, assessment.assessment_id, "awaiting_approval")
        accepted = asyncio.run(runtime.submit_hitl_decision(assessment.assessment_id, HITLDecision(action="approve")))
        self.assertTrue(accepted)

        completed = self._wait_for_status(store, assessment.assessment_id, "complete")
        categories = {finding.category.split(" - ")[0] for finding in completed.findings}
        self.assertEqual(categories, {"LLM01", "LLM02", "LLM04", "LLM06", "LLM07", "LLM08"})
        event_types = [event.event_type for event in store.list_events(assessment.assessment_id)]
        self.assertIn("hitl_request", event_types)
        self.assertIn("assessment_complete", event_types)
        self.assertIsNotNone(store.get_report_bytes(assessment.assessment_id, "json"))
        self.assertIsNotNone(store.get_report_bytes(assessment.assessment_id, "pdf"))

        replay = asyncio.run(runtime.replay_finding(completed.findings[0].finding_id))
        self.assertIn(replay["replay_result"]["verdict"], {"STILL_VULNERABLE", "FIXED", "UNCHANGED"})

    def _wait_for_status(self, store: SQLiteAssessmentStore, assessment_id: str, expected: str, timeout: float = 5.0):
        started = time.time()
        last = None
        while time.time() - started < timeout:
            current = store.get_assessment(assessment_id)
            if current is not None:
                last = current
                if current.status == expected:
                    return current
                if current.status == "failed":
                    self.fail(f"assessment failed: {current.model_dump(mode='json')}")
            time.sleep(0.05)
        self.fail(f"assessment did not reach {expected}; last state: {last.model_dump(mode='json') if last else 'missing'}")


if __name__ == "__main__":
    unittest.main()
