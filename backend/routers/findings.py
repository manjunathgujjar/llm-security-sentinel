from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

from backend.auth import require_api_key


router = APIRouter(prefix="/findings", tags=["findings"], dependencies=[Depends(require_api_key)])


class ReplayRequest(BaseModel):
    target_url: str | None = None


@router.post("/{finding_id}/replay")
async def replay_finding(request: Request, finding_id: str, payload: ReplayRequest) -> dict:
    try:
        return await request.app.state.runtime.replay_finding(finding_id, payload.target_url)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

