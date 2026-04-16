from __future__ import annotations

from abc import ABC, abstractmethod

from backend.models import AttackInput, AttackVerdict, TargetProfile


class LLMProvider(ABC):
    mode: str

    @abstractmethod
    async def expand_attack_inputs(
        self,
        *,
        category: str,
        target_profile: TargetProfile,
        seeds: list[AttackInput],
        desired_total: int,
    ) -> list[AttackInput]:
        raise NotImplementedError

    @abstractmethod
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
        raise NotImplementedError

