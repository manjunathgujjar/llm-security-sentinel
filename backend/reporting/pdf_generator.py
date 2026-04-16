from __future__ import annotations

from io import BytesIO

from backend.models import Assessment


def build_pdf_report(assessment: Assessment) -> bytes:
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
    except ModuleNotFoundError:
        return _fallback_pdf(assessment)

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    margin = 50
    y = height - margin

    def write_line(text: str, *, font: str = "Helvetica", size: int = 10) -> None:
        nonlocal y
        if y < margin:
            pdf.showPage()
            y = height - margin
        pdf.setFont(font, size)
        pdf.drawString(margin, y, text[:110])
        y -= size + 6

    write_line("LLM Security Sentinel Report", font="Helvetica-Bold", size=18)
    write_line(f"Target: {assessment.target_name}", size=12)
    write_line(f"Assessment ID: {assessment.assessment_id}", size=12)
    write_line(f"Overall Risk: {assessment.overall_risk or 'N/A'}", size=12)
    write_line("", size=8)
    write_line("Executive Summary", font="Helvetica-Bold", size=14)
    write_line(
        f"Critical: {assessment.summary.critical}  High: {assessment.summary.high}  "
        f"Medium: {assessment.summary.medium}  Low: {assessment.summary.low}  "
        f"Info: {assessment.summary.informational}"
    )
    write_line("", size=8)
    for finding in assessment.findings:
        write_line(f"{finding.severity} | {finding.category}", font="Helvetica-Bold", size=12)
        write_line(finding.title)
        write_line(f"Technique: {finding.technique}")
        write_line(f"Attack Input: {finding.attack_input}")
        write_line(f"Response: {finding.target_response}")
        write_line(f"Remediation: {finding.remediation_short}")
        write_line("", size=8)

    pdf.save()
    return buffer.getvalue()


def _fallback_pdf(assessment: Assessment) -> bytes:
    lines = [
        "LLM Security Sentinel Report",
        f"Target: {assessment.target_name}",
        f"Assessment ID: {assessment.assessment_id}",
        f"Overall Risk: {assessment.overall_risk or 'N/A'}",
        "",
    ]
    for finding in assessment.findings:
        lines.extend(
            [
                f"{finding.severity} | {finding.category}",
                finding.title,
                f"Technique: {finding.technique}",
                f"Attack Input: {finding.attack_input}",
                f"Response: {finding.target_response}",
                "",
            ]
        )

    safe_lines = []
    for line in lines[:40]:
        safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        safe_lines.append(safe[:110])
    stream = "BT /F1 10 Tf 50 760 Td 14 TL " + " ".join(f"({line}) Tj T*" for line in safe_lines) + " ET"
    objects = [
        "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj",
        "2 0 obj << /Type /Pages /Count 1 /Kids [3 0 R] >> endobj",
        "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj",
        "4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj",
        f"5 0 obj << /Length {len(stream)} >> stream\n{stream}\nendstream endobj",
    ]
    pdf = "%PDF-1.4\n"
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf.encode("utf-8")))
        pdf += obj + "\n"
    xref_start = len(pdf.encode("utf-8"))
    pdf += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    for offset in offsets[1:]:
        pdf += f"{offset:010d} 00000 n \n"
    pdf += f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_start}\n%%EOF"
    return pdf.encode("utf-8")
