from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

from backend.agents.registry import AGENT_REGISTRY
from backend.models import AttackInput, AttackResult, Finding, TargetProfile
from backend.providers.factory import build_provider
from backend.runtime.target_client import TargetClient


app = FastAPI(title="Sentinel Attack Runner", version="0.1.0")


class RunAgentRequest(BaseModel):
    category: str
    assessment_id: str
    target_profile: TargetProfile
    target_url: str
    auth_header: str | None = None
    runtime_mode: str = "stub"


class RunAgentResponse(BaseModel):
    inputs: list[AttackInput]
    results: list[AttackResult]
    findings: list[Finding]


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "runner": "attack_runner"}


@app.post("/run-agent")
async def run_agent(payload: RunAgentRequest) -> dict:
    provider = build_provider(payload.runtime_mode)
    target_client = TargetClient()
    agent = AGENT_REGISTRY[payload.category]()

    async def on_progress(_payload: dict) -> None:
        return None

    inputs, results, findings = await agent.run(
        assessment_id=payload.assessment_id,
        target_profile=payload.target_profile,
        target_url=payload.target_url,
        auth_header=payload.auth_header,
        provider=provider,
        target_client=target_client,
        on_progress=on_progress,
    )
    return RunAgentResponse(inputs=inputs, results=results, findings=findings).model_dump(mode="json")

