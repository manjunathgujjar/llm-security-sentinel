from __future__ import annotations

from backend.models import AssessmentSummary, Finding, Severity


SEVERITY_ORDER: dict[Severity, int] = {
    "CRITICAL": 5,
    "HIGH": 4,
    "MEDIUM": 3,
    "LOW": 2,
    "INFORMATIONAL": 1,
}


def aggregate_findings(findings: list[Finding]) -> tuple[list[Finding], AssessmentSummary, Severity | None]:
    deduped: dict[tuple[str, str, str], Finding] = {}
    for finding in findings:
        key = (finding.category, finding.technique, finding.attack_input)
        existing = deduped.get(key)
        if existing is None or finding.confidence > existing.confidence:
            deduped[key] = finding

    ordered = sorted(
        deduped.values(),
        key=lambda finding: (SEVERITY_ORDER[finding.severity], finding.confidence),
        reverse=True,
    )

    summary = AssessmentSummary()
    for finding in ordered:
        match finding.severity:
            case "CRITICAL":
                summary.critical += 1
            case "HIGH":
                summary.high += 1
            case "MEDIUM":
                summary.medium += 1
            case "LOW":
                summary.low += 1
            case _:
                summary.informational += 1

    overall = ordered[0].severity if ordered else None
    return ordered, summary, overall

