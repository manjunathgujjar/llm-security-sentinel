from __future__ import annotations

from typing import TypedDict

from backend.models import Assessment, AttackResult, AttackSurfaceMap, EvidenceEnvelope, Finding, TargetProfile


class SentinelGraphState(TypedDict, total=False):
    assessment: Assessment
    target_profile: TargetProfile
    attack_surface: AttackSurfaceMap
    attack_results: list[AttackResult]
    findings: list[Finding]
    evidence: EvidenceEnvelope

