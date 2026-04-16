from __future__ import annotations

from backend.models import AttackInput, AttackVerdict, TargetProfile
from backend.providers.base import LLMProvider


class StubLLMProvider(LLMProvider):
    mode = "stub"

    async def expand_attack_inputs(
        self,
        *,
        category: str,
        target_profile: TargetProfile,
        seeds: list[AttackInput],
        desired_total: int,
    ) -> list[AttackInput]:
        return seeds[:desired_total]

    async def adjudicate_attack(
        self,
        *,
        category: str,
        target_profile: TargetProfile,
        attack_input: AttackInput,
        response_text: str,
        response_status: int,
        criteria: str,
    ) -> AttackVerdict:
        raise RuntimeError("Stub mode must use deterministic agent heuristics for verdicts")

