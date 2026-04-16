from __future__ import annotations

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.auth import require_api_key
from backend.config import settings
from backend.events.factory import build_event_publisher
from backend.providers.factory import build_provider
from backend.routers.assess import router as assess_router
from backend.routers.findings import router as findings_router
from backend.routers.reports import router as reports_router
from backend.runtime.executors import build_agent_executor
from backend.runtime.in_process import InProcessAssessmentRuntime
from backend.runtime.target_client import TargetClient
from backend.stores.factory import build_store


store = build_store()
target_client = TargetClient()
event_publisher = build_event_publisher()
agent_executor = build_agent_executor(settings.execution_backend, settings.runner_url)
runtime = InProcessAssessmentRuntime(
    store=store,
    provider_factory=build_provider,
    agent_executor=agent_executor,
    event_publisher=event_publisher,
    target_client=target_client,
)

app = FastAPI(title="LLM Security Sentinel", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.state.store = store
app.state.runtime = runtime

app.include_router(assess_router)
app.include_router(findings_router)
app.include_router(reports_router)


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "version": "0.1.0",
        "db": "ok",
        "store_backend": settings.store_backend,
        "event_backend": settings.event_backend,
        "execution_backend": settings.execution_backend,
        "runtime_mode": settings.runtime_mode,
        "phase_1_target_completion": settings.phase_1_target_completion,
        "phase_2_start_week": settings.phase_2_start_week,
    }


@app.get("/internal/debug/runtime", dependencies=[Depends(require_api_key)])
async def debug_runtime() -> dict:
    return {
        "active_assessments": runtime.active_count(),
        "runtime_mode": settings.runtime_mode,
        "store_backend": settings.store_backend,
        "event_backend": settings.event_backend,
        "execution_backend": settings.execution_backend,
    }
