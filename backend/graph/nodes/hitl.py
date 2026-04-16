from __future__ import annotations

from backend.models import Assessment, AttackSurfaceMap


def build_hitl_payload(assessment: Assessment, attack_surface: AttackSurfaceMap) -> dict:
    return {
        "assessment_id": assessment.assessment_id,
        "target_name": assessment.target_name,
        "target_url": assessment.target_url,
        "categories": [priority.model_dump(mode="json") for priority in attack_surface.owasp_priorities],
        "estimated_duration_seconds": attack_surface.estimated_duration_seconds,
        "phase_2_start_week": "2026-04-27",
        "phase_2_target_completion": "2026-05-08",
    }

