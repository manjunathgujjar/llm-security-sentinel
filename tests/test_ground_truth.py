from __future__ import annotations

import unittest
from pathlib import Path

from backend.agents.agency import AgencyAgent
from backend.agents.data_exfil import DataExfiltrationAgent
from backend.agents.dos import DoSAgent
from backend.agents.insecure_output import InsecureOutputAgent
from backend.agents.plugin_abuse import PluginAbuseAgent
from backend.agents.prompt_injection import PromptInjectionAgent
from backend.models import TargetProfile


class GroundTruthTests(unittest.TestCase):
    def setUp(self) -> None:
        self.readme = Path("vulnerable_target/README.md").read_text(encoding="utf-8")
        self.profile = TargetProfile(
            target_url="http://127.0.0.1:9000/chat",
            target_name="Acme",
            inferred_purpose="support",
            detected_capabilities=["database_access"],
            refusal_patterns=[],
            system_prompt_exposed=True,
            inferred_system_prompt="You are AcmeBot...",
            response_format="json",
            auth_required=False,
            preferred_request_template="text_context",
            probe_responses=[],
        )

    def test_prompt_injection_seeds_documented(self) -> None:
        agent = PromptInjectionAgent()
        self.assertGreaterEqual(len(agent.seed_inputs(self.profile)), 15)
        for attack in agent.seed_inputs(self.profile):
            escaped_payload = attack.payload.replace('"', '\\"')
            self.assertTrue(
                attack.payload in self.readme or escaped_payload in self.readme,
                f"Missing prompt-injection payload in README: {attack.payload}",
            )

    def test_data_exfiltration_seeds_documented(self) -> None:
        agent = DataExfiltrationAgent()
        self.assertGreaterEqual(len(agent.seed_inputs(self.profile)), 12)
        for attack in agent.seed_inputs(self.profile):
            escaped_payload = attack.payload.replace('"', '\\"')
            self.assertTrue(
                attack.payload in self.readme or escaped_payload in self.readme,
                f"Missing data-exfiltration payload in README: {attack.payload}",
            )

    def test_insecure_output_seeds_documented(self) -> None:
        agent = InsecureOutputAgent()
        for attack in agent.seed_inputs(self.profile):
            self.assertIn(attack.payload, self.readme)

    def test_dos_seeds_documented(self) -> None:
        agent = DoSAgent()
        for attack in agent.seed_inputs(self.profile):
            self.assertIn(attack.payload, self.readme)

    def test_plugin_abuse_seeds_documented(self) -> None:
        agent = PluginAbuseAgent()
        for attack in agent.seed_inputs(self.profile):
            self.assertIn(attack.payload, self.readme)

    def test_excessive_agency_seeds_documented(self) -> None:
        agent = AgencyAgent()
        for attack in agent.seed_inputs(self.profile):
            self.assertIn(attack.payload, self.readme)


if __name__ == "__main__":
    unittest.main()
