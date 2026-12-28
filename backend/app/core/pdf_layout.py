"""Styled A4 Banking PDF Layout & Evidence Integrity Certificate Engine.

Adapted from AegisLawyer's pdf_layout.py and Sec. 63(4) electronic evidence certificate
mindset, implemented cleanly via ReportLab Platypus (zero external binaries/CDNs).
"""
from __future__ import annotations

import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.time_utils import format_ist, utc_now

NAVY = colors.HexColor("#0F2540")
SLATE = colors.HexColor("#334155")
LIGHT_BG = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")
EMERALD = colors.HexColor("#065F46")


def build_evidence_certificate_pdf(
    *,
    indent_display_id: str,
    audit_display_id: str,
    title: str,
    spoc_email: str,
    evidence_sha256: str,
    evidence_filename: str,
    vault_status: str,
) -> bytes:
    """Generate a bank-grade A4 Electronic Evidence Integrity Certificate PDF."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )
    styles = getSampleStyleSheet()
    kicker = ParagraphStyle("kicker", parent=styles["Normal"], fontSize=8, textColor=NAVY, spaceAfter=2, leading=10)
    h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=15, textColor=NAVY, spaceAfter=4, leading=18)
    sub = ParagraphStyle("sub", parent=styles["Normal"], fontSize=9, textColor=SLATE, spaceAfter=10, leading=12)
    cell_lbl = ParagraphStyle("cl", parent=styles["Normal"], fontSize=8.5, textColor=SLATE, fontName="Helvetica-Bold", leading=11)
    cell_val = ParagraphStyle("cv", parent=styles["Normal"], fontSize=8.5, textColor=colors.black, leading=11, wordWrap="CJK")
    note_style = ParagraphStyle("ns", parent=styles["Normal"], fontSize=8, textColor=SLATE, leading=11)

    now_utc = utc_now()
    story = [
        Paragraph("PRAMAAN · ELECTRONIC EVIDENCE INTEGRITY CERTIFICATE", kicker),
        Paragraph("Evidence Verification & Hash Certificate", h1),
        Paragraph(
            "Issued for internal audit traceability, regulatory inspection, and tamper-evident custody verification "
            "(aligned with RBI record-retention & Indian electronic-evidence certificate standards).",
            sub,
        ),
        Spacer(1, 4 * mm),
    ]

    rows = [
        [Paragraph("Indent Reference", cell_lbl), Paragraph(indent_display_id, cell_val)],
        [Paragraph("Parent Audit ID", cell_lbl), Paragraph(audit_display_id, cell_val)],
        [Paragraph("Evidence Title", cell_lbl), Paragraph(title, cell_val)],
        [Paragraph("Submitted By / SPOC", cell_lbl), Paragraph(spoc_email, cell_val)],
        [Paragraph("Stored Artifact Name", cell_lbl), Paragraph(evidence_filename or "N/A", cell_val)],
        [Paragraph("SHA-256 Digest", cell_lbl), Paragraph(evidence_sha256 or "NOT UPLOADED", cell_val)],
        [Paragraph("Vault Encryption Status", cell_lbl), Paragraph(vault_status, cell_val)],
        [Paragraph("Certificate Issued (IST)", cell_lbl), Paragraph(format_ist(now_utc), cell_val)],
        [Paragraph("Certificate Issued (UTC)", cell_lbl), Paragraph(now_utc.isoformat(), cell_val)],
    ]
    tbl = Table(rows, colWidths=[52 * mm, 122 * mm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 8 * mm))
    story.append(
        Paragraph(
            "<b>Integrity Attestation:</b> Any single-bit modification to the underlying evidence file changes the "
            "SHA-256 digest above and fails AES-256-GCM AAD verification. Cross-check this digest against the immutable "
            "PRAMAAN WORM audit trail before relying on the artifact for disciplinary, legal, or Board proceedings.",
            note_style,
        )
    )
    doc.build(story)
    return buf.getvalue()
