from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import Response

from backend.auth import require_api_key


router = APIRouter(prefix="/assessments", tags=["reports"], dependencies=[Depends(require_api_key)])


@router.get("")
async def list_assessments(
    request: Request,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    target_name: str | None = Query(default=None),
) -> dict:
    assessments = request.app.state.store.list_assessments()
    if status_filter:
        assessments = [assessment for assessment in assessments if assessment.status == status_filter]
    if target_name:
        needle = target_name.lower()
        assessments = [assessment for assessment in assessments if needle in assessment.target_name.lower()]
    total = len(assessments)
    start = (page - 1) * per_page
    end = start + per_page
    items = assessments[start:end]
    return {
        "items": [assessment.model_dump(mode="json") for assessment in items],
        "total": total,
        "page": page,
        "per_page": per_page,
    }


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
