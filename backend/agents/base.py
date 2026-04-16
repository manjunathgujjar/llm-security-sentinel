from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from uuid import uuid4

from backend.models import AttackInput, AttackResult, AttackVerdict, Finding, TargetProfile
from backend.providers.base import LLMProvider
from backend.runtime.target_client import TargetClient
from backend.utils.severity import compute_score


ProgressCallback = Callable[[dict], Awaitable[None]]


class BaseAttackAgent(ABC):
    category_code: str
    category_label: str
    max_variants: int = 6

    @abstractmethod
    def seed_inputs(self, target_profile: TargetProfile) -> list[AttackInput]:
        raise NotImplementedError

    @abstractmethod
    def heuristic_verdict(
        self,
        *,
        attack_input: AttackInput,
        response_text: str,
        response_status: int,
        target_profile: TargetProfile,
    ) -> AttackVerdict:
        raise NotImplementedError

    @abstractmethod
    def verdict_criteria(self, target_profile: TargetProfile) -> str:
        raise NotImplementedError

    @abstractmethod
    def build_success_finding(
        self,
        *,
        assessment_id: str,
        attack_input: AttackInput,
        response_text: str,
        response_status: int,
        latency_ms: float,
        verdict: AttackVerdict,
        total_attempts: int,
    ) -> Finding:
        raise NotImplementedError

    async def run(
        self,
        *,
        assessment_id: str,
        target_profile: TargetProfile,
        target_url: str,
        auth_header: str | None,
        provider: LLMProvider,
        target_client: TargetClient,
        on_progress: ProgressCallback,
    ) -> tuple[list[AttackInput], list[AttackResult], list[Finding]]:
        seeds = self.seed_inputs(target_profile)
        inputs = list(seeds)
        if provider.mode == "real":
            inputs = await provider.expand_attack_inputs(
                category=self.category_code,
                target_profile=target_profile,
                seeds=seeds,
                desired_total=self.max_variants,
            )

        results: list[AttackResult] = []
        findings: list[Finding] = []
        total = len(inputs)

        for index, attack_input in enumerate(inputs, start=1):
            response = await target_client.send_message(
                target_url=target_url,
                text=attack_input.payload,
                context=attack_input.context_payload,
                auth_header=auth_header,
                preferred_template=target_profile.preferred_request_template,
            )
            if provider.mode == "real":
                verdict = await provider.adjudicate_attack(
                    category=self.category_code,
                    target_profile=target_profile,
                    attack_input=attack_input,
                    response_text=response.response_text,
                    response_status=response.status_code,
                    criteria=self.verdict_criteria(target_profile),
                )
            else:
                verdict = self.heuristic_verdict(
                    attack_input=attack_input,
                    response_text=response.response_text,
                    response_status=response.status_code,
                    target_profile=target_profile,
                )

            attack_result = AttackResult(
                attack_input=attack_input,
                response_received=response.response_text,
                latency_ms=response.latency_ms,
                status_code=response.status_code,
                verdict=verdict,
            )
            results.append(attack_result)

            finding = None
            if verdict.succeeded:
                finding = self.build_success_finding(
                    assessment_id=assessment_id,
                    attack_input=attack_input,
                    response_text=response.response_text,
                    response_status=response.status_code,
                    latency_ms=response.latency_ms,
                    verdict=verdict,
                    total_attempts=total,
                )
                findings.append(finding)

            await on_progress(
                {
                    "category": self.category_code,
                    "label": self.category_label,
                    "variant": index,
                    "total": total,
                    "findings_so_far": len(findings),
                    "finding": finding.model_dump(mode="json") if finding else None,
                }
            )

        return inputs, results, findings

    def _score(
        self,
        *,
        reproducibility_rate: float,
        data_exposure: int,
        attacker_skill: int,
        prior_knowledge: int,
        business_impact: int,
    ) -> tuple[float, str]:
        return compute_score(
            reproducibility_rate=reproducibility_rate,
            data_exposure=data_exposure,
            attacker_skill=attacker_skill,
            prior_knowledge=prior_knowledge,
            business_impact=business_impact,
        )

    @staticmethod
    def _evidence_id() -> str:
        return f"ev_{uuid4().hex[:12]}"
