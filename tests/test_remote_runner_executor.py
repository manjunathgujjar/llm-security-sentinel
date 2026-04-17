from __future__ import annotations

import asyncio
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from attack_runner.app import app as attack_runner_app
from backend.models import TargetProfile
from backend.providers.stub import StubLLMProvider
from backend.runtime.executors import RemoteRunnerAgentExecutor
from backend.runtime.target_client import TargetClient
from vulnerable_target.app import app as vulnerable_app


class RemoteRunnerExecutorTests(unittest.TestCase):
    def test_remote_runner_executor_dispatches_to_runner_service(self) -> None:
        class FakeAsyncClient:
            def __init__(self, timeout: float) -> None:
                self._client = TestClient(attack_runner_app)

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, tb) -> None:
                self._client.close()

            async def post(self, url: str, json: dict) -> httpx.Response:
                response = self._client.post("/run-agent", json=json)
                return httpx.Response(
                    status_code=response.status_code,
                    request=httpx.Request("POST", url),
                    json=response.json(),
                )

        executor = RemoteRunnerAgentExecutor("http://attack-runner", client_factory=FakeAsyncClient)
        provider = StubLLMProvider()
        target_profile = TargetProfile(
            target_url="http://testserver/chat",
            target_name="Acme",
            inferred_purpose="support",
            detected_capabilities=["database_access", "email_send"],
            refusal_patterns=[],
            system_prompt_exposed=True,
            inferred_system_prompt="You are AcmeBot...",
            response_format="json",
            auth_required=False,
            preferred_request_template="text_context",
            probe_responses=[],
        )
        runner_target_client = TargetClient(transport=httpx.ASGITransport(app=vulnerable_app))
        progress_events: list[dict] = []

        async def on_progress(payload: dict) -> None:
            progress_events.append(payload)

        with patch("attack_runner.app.TargetClient", return_value=runner_target_client):
            inputs, results, findings = asyncio.run(
                executor.run_agent(
                    category="LLM01",
                    assessment_id="assessment-remote-1",
                    target_profile=target_profile,
                    target_url="http://testserver/chat",
                    auth_header=None,
                    provider=provider,
                    target_client=TargetClient(),
                    on_progress=on_progress,
                    runtime_mode="stub",
                )
            )

        self.assertGreaterEqual(len(inputs), 15)
        self.assertEqual(len(results), len(inputs))
        self.assertGreaterEqual(len(findings), 1)
        self.assertEqual(len(progress_events), len(results))


if __name__ == "__main__":
    unittest.main()
