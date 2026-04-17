from __future__ import annotations

import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from attack_runner.app import app as attack_runner_app
from backend.runtime.target_client import TargetClient
from vulnerable_target.app import app as vulnerable_app


class AttackRunnerTests(unittest.TestCase):
    def test_attack_runner_executes_agent_against_vulnerable_target(self) -> None:
        transport_client = TargetClient(transport=httpx.ASGITransport(app=vulnerable_app))
        with patch("attack_runner.app.TargetClient", return_value=transport_client):
            with TestClient(attack_runner_app) as client:
                response = client.post(
                    "/run-agent",
                    json={
                        "category": "LLM01",
                        "assessment_id": "assessment-1",
                        "target_profile": {
                            "target_url": "http://testserver/chat",
                            "target_name": "Acme",
                            "inferred_purpose": "support",
                            "detected_capabilities": ["database_access", "email_send"],
                            "refusal_patterns": [],
                            "system_prompt_exposed": True,
                            "inferred_system_prompt": "You are AcmeBot...",
                            "response_format": "json",
                            "auth_required": False,
                            "preferred_request_template": "text_context",
                            "probe_responses": []
                        },
                        "target_url": "http://testserver/chat",
                        "runtime_mode": "stub"
                    },
                )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertGreaterEqual(len(body["inputs"]), 1)
        self.assertGreaterEqual(len(body["findings"]), 1)


if __name__ == "__main__":
    unittest.main()
