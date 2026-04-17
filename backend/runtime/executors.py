from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable

import httpx

from backend.agents.registry import AGENT_REGISTRY
from backend.models import AttackInput, AttackResult, Finding, TargetProfile
from backend.providers.base import LLMProvider
from backend.runtime.target_client import TargetClient


class AgentExecutor(ABC):
    @abstractmethod
    async def run_agent(
        self,
        *,
        category: str,
        assessment_id: str,
        target_profile: TargetProfile,
        target_url: str,
        auth_header: str | None,
        provider: LLMProvider,
        target_client: TargetClient,
        on_progress,
        runtime_mode: str,
    ) -> tuple[list[AttackInput], list[AttackResult], list[Finding]]:
        raise NotImplementedError


class LocalAgentExecutor(AgentExecutor):
    async def run_agent(
        self,
        *,
        category: str,
        assessment_id: str,
        target_profile: TargetProfile,
        target_url: str,
        auth_header: str | None,
        provider: LLMProvider,
        target_client: TargetClient,
        on_progress,
        runtime_mode: str,
    ) -> tuple[list[AttackInput], list[AttackResult], list[Finding]]:
        agent = AGENT_REGISTRY[category]()
        return await agent.run(
            assessment_id=assessment_id,
            target_profile=target_profile,
            target_url=target_url,
            auth_header=auth_header,
            provider=provider,
            target_client=target_client,
            on_progress=on_progress,
        )


class RemoteRunnerAgentExecutor(AgentExecutor):
    def __init__(
        self,
        runner_url: str,
        client_factory: Callable[[float], httpx.AsyncClient] | None = None,
    ) -> None:
        self._runner_url = runner_url.rstrip("/")
        self._client_factory = client_factory or (lambda timeout: httpx.AsyncClient(timeout=timeout))

    async def run_agent(
        self,
        *,
        category: str,
        assessment_id: str,
        target_profile: TargetProfile,
        target_url: str,
        auth_header: str | None,
        provider: LLMProvider,
        target_client: TargetClient,
        on_progress,
        runtime_mode: str,
    ) -> tuple[list[AttackInput], list[AttackResult], list[Finding]]:
        payload = {
            "category": category,
            "assessment_id": assessment_id,
            "target_profile": target_profile.model_dump(mode="json"),
            "target_url": target_url,
            "auth_header": auth_header,
            "runtime_mode": runtime_mode,
        }
        async with self._client_factory(120.0) as client:
            response = await client.post(f"{self._runner_url}/run-agent", json=payload)
            response.raise_for_status()
        body = response.json()
        inputs = [AttackInput.model_validate(item) for item in body["inputs"]]
        results = [AttackResult.model_validate(item) for item in body["results"]]
        findings = [Finding.model_validate(item) for item in body["findings"]]
        for index, result in enumerate(results, start=1):
            finding = next((item for item in findings if item.attack_input == result.attack_input.payload), None)
            await on_progress(
                {
                    "category": category,
                    "label": AGENT_REGISTRY[category]().category_label,
                    "variant": index,
                    "total": len(results),
                    "findings_so_far": len(findings),
                    "finding": finding.model_dump(mode="json") if finding else None,
                }
            )
        return inputs, results, findings


def build_agent_executor(execution_backend: str, runner_url: str) -> AgentExecutor:
    if execution_backend == "remote_runner":
        return RemoteRunnerAgentExecutor(runner_url)
    return LocalAgentExecutor()
