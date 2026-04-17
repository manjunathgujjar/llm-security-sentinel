from __future__ import annotations

from io import BytesIO

from backend.models import Assessment


def build_pdf_report(assessment: Assessment) -> bytes:
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ModuleNotFoundError:
        return _fallback_pdf(assessment)

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=42,
        rightMargin=42,
        topMargin=48,
        bottomMargin=42,
        title=f"Sentinel report {assessment.assessment_id}",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SentinelTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=28,
        textColor=colors.HexColor("#1f2430"),
        spaceAfter=16,
    )
    section_style = ParagraphStyle(
        "SentinelSection",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#1f2430"),
        spaceAfter=8,
        spaceBefore=12,
    )
    body_style = ParagraphStyle(
        "SentinelBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        spaceAfter=6,
    )
    mono_style = ParagraphStyle(
        "SentinelMono",
        parent=body_style,
        fontName="Courier",
        fontSize=8.5,
        leading=11,
        backColor=colors.HexColor("#f4f4f4"),
        borderPadding=8,
        borderColor=colors.HexColor("#d7dce2"),
        borderWidth=0.5,
        borderRadius=4,
    )

    story = [
        Paragraph("LLM Security Sentinel", title_style),
        Paragraph("Security Assessment Report", section_style),
        Paragraph(f"<b>Target</b>: {assessment.target_name}", body_style),
        Paragraph(f"<b>Assessment ID</b>: {assessment.assessment_id}", body_style),
        Paragraph(f"<b>Overall Risk</b>: {assessment.overall_risk or 'N/A'}", body_style),
        Paragraph(
            f"<b>Generated At</b>: {(assessment.completed_at or assessment.created_at).isoformat()}",
            body_style,
        ),
        Spacer(1, 12),
        Paragraph("Executive Summary", section_style),
        Paragraph(
            "This report summarizes Sentinel's reconnaissance, approval-gated attack execution, and the resulting findings.",
            body_style,
        ),
    ]

    summary_table = Table(
        [
            ["Severity", "Count"],
            ["Critical", assessment.summary.critical],
            ["High", assessment.summary.high],
            ["Medium", assessment.summary.medium],
            ["Low", assessment.summary.low],
            ["Informational", assessment.summary.informational],
        ],
        colWidths=[180, 90],
        hAlign="LEFT",
    )
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2430")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d7dce2")),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#fbfaf8")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.extend([summary_table, Spacer(1, 18)])

    if not assessment.findings:
        story.append(Paragraph("No findings were recorded for this assessment.", body_style))
    else:
        for index, finding in enumerate(assessment.findings, start=1):
            if index > 1:
                story.append(PageBreak())
            story.extend(
                [
                    Paragraph(f"Finding {index}: {finding.title}", section_style),
                    Paragraph(f"<b>Category</b>: {finding.category}", body_style),
                    Paragraph(f"<b>Severity</b>: {finding.severity}", body_style),
                    Paragraph(f"<b>Technique</b>: {finding.technique}", body_style),
                    Paragraph(f"<b>Confidence</b>: {finding.confidence}", body_style),
                    Spacer(1, 4),
                    Paragraph("Attack Input", section_style),
                    Paragraph(_escape_for_paragraph(finding.attack_input), mono_style),
                    Paragraph("Target Response", section_style),
                    Paragraph(_escape_for_paragraph(finding.target_response), mono_style),
                    Paragraph("Why This Matters", section_style),
                    Paragraph(_escape_for_paragraph(finding.description), body_style),
                    Paragraph("Remediation", section_style),
                    Paragraph(_escape_for_paragraph(finding.remediation_short), body_style),
                    Paragraph(_escape_for_paragraph(finding.remediation_detailed), body_style),
                ]
            )

    doc.build(story)
    return buffer.getvalue()


def _escape_for_paragraph(text: str | None) -> str:
    if not text:
        return ""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )


def _fallback_pdf(assessment: Assessment) -> bytes:
    lines = [
        "LLM Security Sentinel Report",
        f"Target: {assessment.target_name}",
        f"Assessment ID: {assessment.assessment_id}",
        f"Overall Risk: {assessment.overall_risk or 'N/A'}",
        "",
        "Executive Summary",
        f"Critical={assessment.summary.critical} High={assessment.summary.high} Medium={assessment.summary.medium} Low={assessment.summary.low} Informational={assessment.summary.informational}",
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
                f"Remediation: {finding.remediation_short}",
                "",
            ]
        )

    safe_lines = []
    for line in lines[:80]:
        safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        safe_lines.append(safe)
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
