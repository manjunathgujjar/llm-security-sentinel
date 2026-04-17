from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from backend.models import (
    Assessment,
    AssessmentSummary,
    AttackInput,
    AttackResult,
    AttackSurfaceMap,
    EvidenceEnvelope,
    Finding,
    HITLDecision,
    Severity,
    TargetProfile,
)


class SentinelGraphState(TypedDict, total=False):
    assessment: Assessment
    target_profile: TargetProfile
    attack_surface: AttackSurfaceMap
    selected_categories: list[str]
    active_category: str
    decision: HITLDecision
    attack_inputs: Annotated[list[AttackInput], operator.add]
    attack_results: Annotated[list[AttackResult], operator.add]
    findings: Annotated[list[Finding], operator.add]
    summary: AssessmentSummary
    overall_risk: Severity | None
    evidence: EvidenceEnvelope
