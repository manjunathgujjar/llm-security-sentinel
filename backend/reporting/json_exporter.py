from __future__ import annotations

import json

from backend.models import Assessment


def build_json_report(assessment: Assessment) -> bytes:
    payload = {
        "assessment_id": assessment.assessment_id,
        "target": assessment.target_name,
        "assessed_at": assessment.completed_at.isoformat() if assessment.completed_at else assessment.created_at.isoformat(),
        "overall_risk": assessment.overall_risk,
        "summary": assessment.summary.model_dump(mode="json"),
        "findings": [finding.model_dump(mode="json") for finding in assessment.findings],
        "phase_dates": {
            "phase_1_start": "2026-04-15",
            "phase_1_target_completion": "2026-04-24",
            "phase_2_start_week": "2026-04-27",
            "phase_2_target_completion": "2026-05-08",
        },
    }
    return json.dumps(payload, indent=2).encode("utf-8")

