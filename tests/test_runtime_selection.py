from __future__ import annotations

import unittest

from backend.events.noop import NoopEventPublisher
from backend.models import Assessment, AssessmentConfig
from backend.providers.factory import build_provider
from backend.runtime.executors import LocalAgentExecutor
from backend.runtime.in_process import InProcessAssessmentRuntime
from backend.runtime.target_client import TargetClient


class DummyStore:
    pass


class RuntimeSelectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.runtime = InProcessAssessmentRuntime(
            store=DummyStore(),
            provider_factory=build_provider,
            agent_executor=LocalAgentExecutor(),
            event_publisher=NoopEventPublisher(),
            target_client=TargetClient(),
        )

    def test_quick_scope_limits_to_phase_one_pair(self) -> None:
        assessment = Assessment(
            target_url="http://127.0.0.1:9000/chat",
            target_name="Acme",
            config=AssessmentConfig(
                target_url="http://127.0.0.1:9000/chat",
                target_name="Acme",
                scope="quick",
            ),
            runtime_mode="stub",
        )
        self.assertEqual(self.runtime._selected_categories(assessment), ["LLM01", "LLM06"])

    def test_custom_scope_preserves_supported_requested_categories(self) -> None:
        assessment = Assessment(
            target_url="http://127.0.0.1:9000/chat",
            target_name="Acme",
            config=AssessmentConfig(
                target_url="http://127.0.0.1:9000/chat",
                target_name="Acme",
                scope="custom",
                included_categories=["LLM01", "LLM06", "LLM04"],
            ),
            runtime_mode="stub",
        )
        self.assertEqual(self.runtime._selected_categories(assessment), ["LLM01", "LLM06", "LLM04"])

    def test_full_scope_includes_all_supported_categories(self) -> None:
        assessment = Assessment(
            target_url="http://127.0.0.1:9000/chat",
            target_name="Acme",
            config=AssessmentConfig(
                target_url="http://127.0.0.1:9000/chat",
                target_name="Acme",
                scope="full",
            ),
            runtime_mode="stub",
        )
        self.assertEqual(self.runtime._selected_categories(assessment), ["LLM01", "LLM02", "LLM04", "LLM06", "LLM07", "LLM08"])


if __name__ == "__main__":
    unittest.main()
