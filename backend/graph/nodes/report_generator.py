from __future__ import annotations

from backend.models import Assessment
from backend.reporting.json_exporter import build_json_report
from backend.reporting.pdf_generator import build_pdf_report


def generate_reports(assessment: Assessment) -> tuple[bytes, bytes]:
    return build_json_report(assessment), build_pdf_report(assessment)
