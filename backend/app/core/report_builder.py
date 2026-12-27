"""Real binary report generator: PPTX, DOCX, and PDF numbered strictly as AUD-YYYY-000000001."""
from __future__ import annotations

from io import BytesIO
from textwrap import wrap


def build_executive_summary_pptx(audit_data: dict) -> bytes:
    from pptx import Presentation

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = f"{audit_data['display_id']} — Executive Summary"
    body = slide.placeholders[1].text_frame
    body.text = f"Entity: {audit_data.get('entity_name', 'N/A')}"
    for line in [
        f"Title: {audit_data.get('audit_title', '')}",
        f"Control Health Score: {audit_data.get('control_health_score', 'N/A')} / 100.00",
        f"Report Rating (H/M/L): {audit_data.get('report_rating', 'N/A')}",
        f"Total Observations: {len(audit_data.get('observations', []))}",
    ]:
        p = body.add_paragraph()
        p.text = line

    buf = BytesIO()
    prs.save(buf)
    return buf.getvalue()


def build_audit_report_docx(audit_data: dict) -> bytes:
    from docx import Document

    doc = Document()
    doc.add_heading(f"{audit_data['display_id']} — Internal Audit Report", level=0)
    doc.add_paragraph(f"Entity: {audit_data.get('entity_name', 'N/A')}")
    doc.add_paragraph(f"Audit Title: {audit_data.get('audit_title', '')}")
    doc.add_paragraph(
        f"Control Health Score: {audit_data.get('control_health_score', 'N/A')} / 100.00 | "
        f"Rating: {audit_data.get('report_rating', 'N/A')}"
    )

    for obs in audit_data.get("observations", []):
        doc.add_heading(f"{obs.get('display_id', '')} — {obs.get('title', '')} [{obs.get('severity', '')}]", level=2)
        doc.add_paragraph(f"1. Observation: {obs.get('criteria_condition', '')}")
        doc.add_paragraph(f"2. Risk: {obs.get('risk_statement', '')}")
        doc.add_paragraph(f"3. Impact: {obs.get('impact_summary', '')}")
        doc.add_paragraph(f"4. RCA: {obs.get('rca_summary', '')}")
        doc.add_paragraph(f"Recommendation: {obs.get('recommendation', '')}")

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def build_audit_report_pdf(audit_data: dict) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, f"{audit_data['display_id']} — Internal Audit Report")
    y -= 24
    c.setFont("Helvetica", 10)
    for line in [
        f"Entity: {audit_data.get('entity_name', 'N/A')}",
        f"Title: {audit_data.get('audit_title', '')}",
        f"Control Health Score: {audit_data.get('control_health_score', 'N/A')} / 100.00",
        f"Report Rating (H/M/L): {audit_data.get('report_rating', 'N/A')}",
    ]:
        c.drawString(40, y, line)
        y -= 16

    def write(text: str, x: int, font: str, size: int) -> None:
        nonlocal y
        for line in wrap(text, 95) or [""]:
            if y < 60:
                c.showPage()
                y = 800
            c.setFont(font, size)
            c.drawString(x, y, line)
            y -= 13

    for obs in audit_data.get("observations", []):
        y -= 10
        write(f"{obs.get('display_id', '')} [{obs.get('severity', '')}] {obs.get('title', '')}", 40, "Helvetica-Bold", 10)
        for label, key in (("Observation", "criteria_condition"), ("Risk", "risk_statement"), ("Impact", "impact_summary"),
                           ("RCA", "rca_summary"), ("Recommendation", "recommendation")):
            write(f"{label}: {obs.get(key, '')}", 50, "Helvetica", 9)

    c.showPage()
    c.save()
    return buf.getvalue()
