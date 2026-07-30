from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from backend.auth import require_api_key
from backend.config import settings
from backend.models import Assessment, AssessmentConfig, HITLDecision


router = APIRouter(prefix="/assess", tags=["assess"], dependencies=[Depends(require_api_key)])


@router.post("/test-connection")
async def test_connection(request: Request, config: AssessmentConfig) -> dict:
    return await request.app.state.runtime.test_connection(config.target_url, config.auth_header)


@router.post("")
async def create_assessment(request: Request, config: AssessmentConfig) -> dict:
    api_key = request.headers.get("Authorization", "")
    if not request.app.state.rate_limiter.consume(api_key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "code": "RATE_LIMIT_EXCEEDED",
                "message": f"Daily assessment limit reached ({settings.daily_assessment_limit} per API key).",
            },
        )
    runtime_mode = config.runtime_mode or settings.runtime_mode
    assessment = Assessment(
        target_url=config.target_url,
        target_name=config.target_name,
        config=config,
        runtime_mode=runtime_mode,
    )
    request.app.state.store.create_assessment(assessment)
    try:
        request.app.state.runtime.start_assessment(assessment)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc
    return {
        "assessment_id": assessment.assessment_id,
        "status": assessment.status,
        "stream_url": f"/assess/{assessment.assessment_id}/stream",
    }


@router.get("/{assessment_id}/stream")
async def stream_assessment(request: Request, assessment_id: str):
    store = request.app.state.store

    async def event_stream():
        last_sequence = 0
        idle_polls = 0
        while True:
            events = store.list_events(assessment_id, after_sequence=last_sequence)
            if events:
                idle_polls = 0
                for event in events:
                    last_sequence = event.sequence or last_sequence
                    yield f"event: {event.event_type}\n"
                    yield f"data: {json.dumps(event.payload)}\n\n"
            else:
                idle_polls += 1
                yield ": keep-alive\n\n"
            assessment = store.get_assessment(assessment_id)
            if assessment and assessment.status in {"complete", "failed", "aborted"} and idle_polls > 2:
                break
            if await request.is_disconnected():
                break
            await asyncio.sleep(1)

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/{assessment_id}/hitl")
async def submit_hitl(request: Request, assessment_id: str, decision: HITLDecision) -> dict:
    accepted = await request.app.state.runtime.submit_hitl_decision(assessment_id, decision)
    if not accepted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found or not awaiting approval")
    return {"status": "acknowledged", "next_status": "running" if decision.action != "reject" else "aborted"}
