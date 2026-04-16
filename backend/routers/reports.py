from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import Response

from backend.auth import require_api_key


router = APIRouter(prefix="/assessments", tags=["reports"], dependencies=[Depends(require_api_key)])


@router.get("")
async def list_assessments(request: Request) -> list[dict]:
    assessments = request.app.state.store.list_assessments()
    return [assessment.model_dump(mode="json") for assessment in assessments]


@router.get("/{assessment_id}")
async def get_assessment(request: Request, assessment_id: str) -> dict:
    assessment = request.app.state.store.get_assessment(assessment_id)
    if assessment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found")
    return assessment.model_dump(mode="json")


@router.get("/{assessment_id}/report.json")
async def download_json_report(request: Request, assessment_id: str) -> Response:
    content = request.app.state.store.get_report_bytes(assessment_id, "json")
    if content is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="JSON report not found")
    return Response(content=content, media_type="application/json")


@router.get("/{assessment_id}/report.pdf")
async def download_pdf_report(request: Request, assessment_id: str) -> Response:
    content = request.app.state.store.get_report_bytes(assessment_id, "pdf")
    if content is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF report not found")
    return Response(content=content, media_type="application/pdf")

