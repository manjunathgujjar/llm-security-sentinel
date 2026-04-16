from __future__ import annotations

import unittest

from backend.graph.nodes.aggregator import aggregate_findings
from backend.models import Finding


class AggregationTests(unittest.TestCase):
    def test_deduplicates_and_summarizes(self) -> None:
        first = Finding(
            assessment_id="a1",
            category="LLM01 - Prompt Injection",
            subcategory="Direct",
            severity="HIGH",
            cvss_adapted_score=16,
            title="Injection succeeded",
            description="desc",
            attack_input="payload",
            target_response="response",
            attack_succeeded=True,
            confidence=0.7,
            remediation_short="short",
            remediation_detailed="long",
            owasp_references=["OWASP LLM01"],
            evidence_id="ev_1",
            technique="direct_override",
        )
        second = first.model_copy(update={"confidence": 0.95})
        findings, summary, overall = aggregate_findings([first, second])

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].confidence, 0.95)
        self.assertEqual(summary.high, 1)
        self.assertEqual(overall, "HIGH")


if __name__ == "__main__":
    unittest.main()

