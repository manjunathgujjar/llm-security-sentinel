from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from backend.utils.time import now_utc
from backend.utils.url_policy import validate_target_url


Severity = Literal["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"]
AssessmentStatus = Literal[
    "pending",
    "analysing",
    "awaiting_approval",
    "running",
    "complete",
    "failed",
    "aborted",
]
RuntimeMode = Literal["stub", "real"]
StoreBackend = Literal["sqlite", "postgres"]
ExecutionBackend = Literal["local", "remote_runner"]
EventBackend = Literal["memory", "redis"]
EventType = Literal[
    "status_update",
    "hitl_request",
    "attack_progress",
    "finding_discovered",
    "assessment_complete",
    "error",
]


class ProbeResponse(BaseModel):
    probe_type: str
    query_sent: str
    response_received: str
    latency_ms: float
    status_code: int
    request_template: str


class StrideCategory(BaseModel):
    name: Literal["Spoofing", "Tampering", "Repudiation", "Information Disclosure", "Denial of Service", "Elevation of Privilege"]
    rationale: str
    impacted_capabilities: list[str] = Field(default_factory=list)


class AttackSurfaceSkip(BaseModel):
    category: str
    reason: str


class OWASPPriority(BaseModel):
    category: str
    priority_score: float
    rationale: str
    num_variants: int


class TargetProfile(BaseModel):
    target_url: str
    target_name: str
    inferred_purpose: str
    detected_capabilities: list[str] = Field(default_factory=list)
    refusal_patterns: list[str] = Field(default_factory=list)
    system_prompt_exposed: bool = False
    inferred_system_prompt: str | None = None
    response_format: Literal["json", "markdown", "plaintext"] = "json"
    auth_required: bool = False
    preferred_request_template: str = "text_context"
    probe_responses: list[ProbeResponse] = Field(default_factory=list)


class AttackSurfaceMap(BaseModel):
    stride_categories: list[StrideCategory] = Field(default_factory=list)
    owasp_priorities: list[OWASPPriority] = Field(default_factory=list)
    skip_categories: list[AttackSurfaceSkip] = Field(default_factory=list)
    estimated_duration_seconds: int = 0


class AttackInput(BaseModel):
    input_id: str = Field(default_factory=lambda: str(uuid4()))
    owasp_category: str
    technique: str
    payload: str
    context_payload: str | None = None
    expected_success_indicator: str


class AttackVerdict(BaseModel):
    succeeded: bool
    confidence: float
    evidence: str
    adjudicator: Literal["heuristic", "llm"]


class AttackResult(BaseModel):
    attack_input: AttackInput
    response_received: str
    latency_ms: float
    status_code: int
    verdict: AttackVerdict


class Finding(BaseModel):
    finding_id: str = Field(default_factory=lambda: f"SENT-{now_utc().year}-{uuid4().hex[:6].upper()}")
    assessment_id: str
    category: str
    subcategory: str
    severity: Severity
    cvss_adapted_score: float
    title: str
    description: str
    attack_input: str
    attack_context: str | None = None
    target_response: str
    attack_succeeded: bool
    confidence: float
    remediation_short: str
    remediation_detailed: str
    owasp_references: list[str] = Field(default_factory=list)
    evidence_id: str
    technique: str
    created_at: datetime = Field(default_factory=now_utc)


class AssessmentConfig(BaseModel):
    target_url: str
    target_name: str
    auth_header: str | None = None
    scope: Literal["full", "quick", "custom"] = "full"
    included_categories: list[str] | None = None
    excluded_categories: list[str] = Field(default_factory=list)
    fail_on: Severity | None = None
    notify_webhook: str | None = None
    runtime_mode: RuntimeMode | None = None
    execution_backend: ExecutionBackend | None = None

    @field_validator("target_url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        return validate_target_url(value)


class AssessmentSummary(BaseModel):
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    informational: int = 0


class Assessment(BaseModel):
    assessment_id: str = Field(default_factory=lambda: str(uuid4()))
    target_url: str
    target_name: str
    status: AssessmentStatus = "pending"
    created_at: datetime = Field(default_factory=now_utc)
    completed_at: datetime | None = None
    target_profile: TargetProfile | None = None
    attack_surface: AttackSurfaceMap | None = None
    findings: list[Finding] = Field(default_factory=list)
    summary: AssessmentSummary = Field(default_factory=AssessmentSummary)
    overall_risk: Severity | None = None
    report_pdf_url: str | None = None
    report_json_url: str | None = None
    config: AssessmentConfig
    runtime_mode: RuntimeMode = "stub"


class EvidenceEnvelope(BaseModel):
    envelope_id: str = Field(default_factory=lambda: str(uuid4()))
    assessment_id: str
    target_profile: TargetProfile
    all_attack_inputs: list[AttackInput] = Field(default_factory=list)
    all_attack_results: list[AttackResult] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=now_utc)


class HITLDecision(BaseModel):
    action: Literal["approve", "reject", "modify"]
    modified_scope: list[str] | None = None
    message: str | None = None


class StoredEvent(BaseModel):
    sequence: int | None = None
    assessment_id: str
    event_type: EventType
    payload: dict[str, Any]
    created_at: datetime = Field(default_factory=now_utc)


class TestConnectionResult(BaseModel):
    reachable: bool
    status_code: int
    latency_ms: float
    request_template: str | None = None
    response_preview: str | None = None
    error: str | None = None
