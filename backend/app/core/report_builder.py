"""Bank-grade binary report generator: 16:9 PPTX, styled A4 PDF, and DOCX.

Uses ReportLab Platypus (tables, banners, wrapped paragraphs — zero canvas truncation)
and python-pptx widescreen 16:9 executive slides (clean KPI cards + tables, zero overflow).
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Any

from app.core.time_utils import format_ist, utc_now

_PDF_FONT_CACHE: dict[str, str] | None = None


def _register_pdf_unicode_fonts() -> tuple[str, str]:
    """Register a UTF-8 TTF font (DejaVu Sans / Noto Sans) supporting ₹ (U+20B9) and — (U+2014)."""
    global _PDF_FONT_CACHE
    if _PDF_FONT_CACHE is not None:
        return _PDF_FONT_CACHE["regular"], _PDF_FONT_CACHE["bold"]

    candidates = (
        ("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", "PramaanNoto"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "PramaanDejaVu"),
    )
    for reg_path, bold_path, base_name in candidates:
        if Path(reg_path).exists() and Path(bold_path).exists():
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont

            reg_name = base_name
            bold_name = f"{base_name}-Bold"
            pdfmetrics.registerFont(TTFont(reg_name, reg_path))
            pdfmetrics.registerFont(TTFont(bold_name, bold_path))
            pdfmetrics.registerFontFamily(base_name, normal=reg_name, bold=bold_name, italic=reg_name, boldItalic=bold_name)
            _PDF_FONT_CACHE = {"regular": reg_name, "bold": bold_name}
            return reg_name, bold_name

    _PDF_FONT_CACHE = {"regular": "Helvetica", "bold": "Helvetica-Bold"}
    return "Helvetica", "Helvetica-Bold"


def _safe(val: Any) -> str:
    if val is None:
        return "—"
    reg_font, _ = _register_pdf_unicode_fonts()
    text = str(val)
    if reg_font != "Helvetica":
        # Full UTF-8 glyph support (₹, —, etc.) with XML escaping for ReportLab Paragraph
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return text.replace("₹", "INR ").replace("—", "-").encode("latin-1", errors="replace").decode("latin-1")


def _human_label(key: str) -> str:
    return key.replace("_", " ").strip().title()


def _flatten_metrics(data: dict[str, Any]) -> tuple[list[tuple[str, str]], list[tuple[str, list[dict[str, Any]]]]]:
    """Split a governance metrics dict into scalar KPI pairs and tabular list sections."""
    kpis: list[tuple[str, str]] = []
    tables: list[tuple[str, list[dict[str, Any]]]] = []
    for k, v in data.items():
        if k == "tab":
            continue
        if isinstance(v, dict):
            for sk, sv in v.items():
                if not isinstance(sv, (dict, list)):
                    kpis.append((f"{_human_label(k)} · {_human_label(sk)}", str(sv)))
            if any(isinstance(sv, (dict, list)) for sv in v.values()):
                rows = [
                    {
                        "Metric": _human_label(sk),
                        "Value": ", ".join(f"{ik}: {iv}" for ik, iv in sv.items())
                        if isinstance(sv, dict)
                        else (", ".join(str(x) for x in sv[:8]) if isinstance(sv, list) else str(sv)),
                    }
                    for sk, sv in v.items()
                ]
                tables.append((_human_label(k), rows[:15]))
        elif isinstance(v, list):
            if v and isinstance(v[0], dict):
                tables.append((_human_label(k), v[:12]))
            elif v:
                kpis.append((_human_label(k), ", ".join(str(x) for x in v[:10])))
            else:
                kpis.append((_human_label(k), "None"))
        else:
            kpis.append((_human_label(k), str(v)))
    return kpis, tables


# ---------------------------------------------------------------------------
# 16:9 Executive PPTX Builders
# ---------------------------------------------------------------------------

def _add_navy_header(slide: Any, prs: Any, title: str, subtitle: str) -> None:
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), prs.slide_width, Inches(1.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = RGBColor(0x0F, 0x25, 0x40)
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.18), Inches(12.2), Inches(0.45))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    sb = slide.shapes.add_textbox(Inches(0.5), Inches(0.62), Inches(12.2), Inches(0.32))
    stf = sb.text_frame
    sp = stf.paragraphs[0]
    sp.text = subtitle
    sp.font.size = Pt(11)
    sp.font.color.rgb = RGBColor(0xBA, 0xE6, 0xFD)


def _add_footer(slide: Any, prs: Any, text: str) -> None:
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    fb = slide.shapes.add_textbox(Inches(0.5), Inches(7.05), prs.slide_width - Inches(1.0), Inches(0.3))
    p = fb.text_frame.paragraphs[0]
    p.text = text
    p.font.size = Pt(9)
    p.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)


def build_acb_governance_pptx(
    tabs_payload: list[tuple[str, str, dict[str, Any]]],
    *,
    financial_year: str = "FY 2026-27",
    quarter: str = "Q3",
) -> bytes:
    """Generate a crash-safe, widescreen 16:9 ACB Governance Board Pack PPTX."""
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    issued_ist = format_ist(utc_now())

    # Cover Slide
    cover = prs.slides.add_slide(blank)
    bg = cover.shapes.add_shape(1, Inches(0), Inches(0), prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = RGBColor(0x0F, 0x25, 0x40)
    bg.line.fill.background()

    ct = cover.shapes.add_textbox(Inches(0.9), Inches(2.2), Inches(11.5), Inches(1.0))
    cp = ct.text_frame.paragraphs[0]
    cp.text = "PRAMAAN · ACB Governance Board Pack"
    cp.font.size = Pt(40)
    cp.font.bold = True
    cp.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    cs = cover.shapes.add_textbox(Inches(0.9), Inches(3.25), Inches(11.5), Inches(0.6))
    csp = cs.text_frame.paragraphs[0]
    csp.text = f"{quarter} {financial_year}  |  Live PostgreSQL Metrics  |  Strictly H / M / L Rating Scale"
    csp.font.size = Pt(18)
    csp.font.color.rgb = RGBColor(0x7D, 0xD3, 0xFC)

    cm = cover.shapes.add_textbox(Inches(0.9), Inches(5.8), Inches(11.5), Inches(0.4))
    cmp = cm.text_frame.paragraphs[0]
    cmp.text = f"Generated: {issued_ist} IST  |  Confidential — For Audit Committee of the Board"
    cmp.font.size = Pt(12)
    cmp.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    # One structured slide per tab (D1–D5)
    for tab_key, tab_title, data in tabs_payload:
        slide = prs.slides.add_slide(blank)
        _add_navy_header(slide, prs, f"{tab_key} — {tab_title}", f"{quarter} {financial_year}  |  Live RBIA Metrics")

        kpis, tables = _flatten_metrics(data)
        # KPI Cards (up to 4 across)
        card_kpis = kpis[:4]
        if card_kpis:
            card_w = Inches(2.9)
            gap = Inches(0.24)
            start_x = Inches(0.5)
            for idx, (lbl, val) in enumerate(card_kpis):
                x = start_x + idx * (card_w + gap)
                box = slide.shapes.add_shape(1, x, Inches(1.32), card_w, Inches(1.12))
                box.fill.solid()
                box.fill.fore_color.rgb = RGBColor(0xF8, 0xFA, 0xFC)
                box.line.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
                tf = box.text_frame
                tf.word_wrap = True
                p1 = tf.paragraphs[0]
                p1.text = lbl[:38]
                p1.font.size = Pt(10)
                p1.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
                p2 = tf.add_paragraph()
                p2.text = val[:24]
                p2.font.size = Pt(22)
                p2.font.bold = True
                p2.font.color.rgb = RGBColor(0x0F, 0x25, 0x40)

        # Add native bar chart for numeric KPIs when available (Decimal only)
        from decimal import Decimal, InvalidOperation

        num_kpis: list[tuple[str, Decimal]] = []
        for mk, mv in kpis:
            try:
                num_kpis.append((mk[:18], Decimal(str(mv).replace(",", ""))))
            except (InvalidOperation, ValueError):
                continue
        if len(num_kpis) >= 2 and not tables:
            from pptx.chart.data import CategoryChartData
            from pptx.enum.chart import XL_CHART_TYPE

            cdata = CategoryChartData()
            cdata.categories = [x[0] for x in num_kpis[:6]]
            cdata.add_series(tab_key, [x[1] for x in num_kpis[:6]])
            slide.shapes.add_chart(
                XL_CHART_TYPE.COLUMN_CLUSTERED,
                Inches(0.5),
                Inches(2.85),
                Inches(12.3),
                Inches(3.7),
                cdata,
            )

        # Remaining KPIs or first table
        y_top = Inches(2.72) if card_kpis else Inches(1.35)
        table_rows: list[tuple[str, str]] = [] if (len(num_kpis) >= 2 and not tables) else kpis[4:12]
        if tables:
            sec_title, rows = tables[0]
            cols = list(rows[0].keys())[:5]
            n_rows = min(len(rows), 8) + 1
            tbl_shape = slide.shapes.add_table(n_rows, len(cols), Inches(0.5), y_top, Inches(12.3), Inches(0.45 * n_rows))
            tbl = tbl_shape.table
            for ci, cname in enumerate(cols):
                cell = tbl.cell(0, ci)
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(0x0F, 0x25, 0x40)
                cell.text = _human_label(cname)[:26]
                for p in cell.text_frame.paragraphs:
                    p.font.size = Pt(10)
                    p.font.bold = True
                    p.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            for ri, row in enumerate(rows[:8], start=1):
                for ci, cname in enumerate(cols):
                    cell = tbl.cell(ri, ci)
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = RGBColor(0xF8, 0xFA, 0xFC) if ri % 2 == 0 else RGBColor(0xFF, 0xFF, 0xFF)
                    cell.text = str(row.get(cname, "—"))[:42]
                    for p in cell.text_frame.paragraphs:
                        p.font.size = Pt(10)
                        p.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
            # Caption above table
            cap = slide.shapes.add_textbox(Inches(0.5), y_top - Inches(0.28), Inches(8), Inches(0.26))
            cp2 = cap.text_frame.paragraphs[0]
            cp2.text = sec_title
            cp2.font.size = Pt(11)
            cp2.font.bold = True
            cp2.font.color.rgb = RGBColor(0x0F, 0x25, 0x40)
        elif table_rows:
            tbl_shape = slide.shapes.add_table(len(table_rows) + 1, 2, Inches(0.5), y_top, Inches(12.3), Inches(0.45 * (len(table_rows) + 1)))
            tbl = tbl_shape.table
            for ci, h in enumerate(("Metric", "Value")):
                cell = tbl.cell(0, ci)
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(0x0F, 0x25, 0x40)
                cell.text = h
                for p in cell.text_frame.paragraphs:
                    p.font.size = Pt(10)
                    p.font.bold = True
                    p.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            for ri, (mk, mv) in enumerate(table_rows, start=1):
                tbl.cell(ri, 0).text = mk[:48]
                tbl.cell(ri, 1).text = mv[:60]
                for ci in (0, 1):
                    for p in tbl.cell(ri, ci).text_frame.paragraphs:
                        p.font.size = Pt(10)
                        p.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

        _add_footer(slide, prs, f"PRAMAAN RBIA  |  {tab_key}: {tab_title}  |  Generated {issued_ist} IST")

    buf = BytesIO()
    prs.save(buf)
    return buf.getvalue()


def build_executive_summary_pptx(audit_data: dict) -> bytes:
    """Generate a widescreen 16:9 Executive Audit Summary PPTX."""
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    issued_ist = format_ist(utc_now())

    slide = prs.slides.add_slide(blank)
    _add_navy_header(
        slide,
        prs,
        f"{audit_data.get('display_id', 'AUD')} — Executive Summary",
        f"{audit_data.get('entity_name', 'N/A')}  |  {audit_data.get('audit_title', '')}",
    )

    kpis = [
        ("Control Health Score", f"{audit_data.get('control_health_score', 'N/A')} / 100"),
        ("Report Rating (H/M/L)", str(audit_data.get("report_rating", "DRAFT"))),
        ("Total Observations", str(len(audit_data.get("observations", [])))),
    ]
    for idx, (lbl, val) in enumerate(kpis):
        x = Inches(0.5) + idx * Inches(4.15)
        box = slide.shapes.add_shape(1, x, Inches(1.4), Inches(3.9), Inches(1.2))
        box.fill.solid()
        box.fill.fore_color.rgb = RGBColor(0xF8, 0xFA, 0xFC)
        box.line.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
        tf = box.text_frame
        p1 = tf.paragraphs[0]
        p1.text = lbl
        p1.font.size = Pt(11)
        p1.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
        p2 = tf.add_paragraph()
        p2.text = val
        p2.font.size = Pt(24)
        p2.font.bold = True
        p2.font.color.rgb = RGBColor(0x0F, 0x25, 0x40)

    obs_list = audit_data.get("observations", [])[:8]
    if obs_list:
        tbl_shape = slide.shapes.add_table(len(obs_list) + 1, 3, Inches(0.5), Inches(3.0), Inches(12.3), Inches(0.45 * (len(obs_list) + 1)))
        tbl = tbl_shape.table
        for ci, h in enumerate(("Observation ID", "Severity", "Title")):
            cell = tbl.cell(0, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(0x0F, 0x25, 0x40)
            cell.text = h
            for p in cell.text_frame.paragraphs:
                p.font.size = Pt(10)
                p.font.bold = True
                p.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        for ri, o in enumerate(obs_list, start=1):
            tbl.cell(ri, 0).text = str(o.get("display_id", ""))
            tbl.cell(ri, 1).text = str(o.get("severity", ""))
            tbl.cell(ri, 2).text = str(o.get("title", ""))[:78]
            for ci in range(3):
                for p in tbl.cell(ri, ci).text_frame.paragraphs:
                    p.font.size = Pt(10)
                    p.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    _add_footer(slide, prs, f"PRAMAAN RBIA  |  Generated {issued_ist} IST")
    buf = BytesIO()
    prs.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Styled A4 Platypus PDF Builders (zero raw canvas truncation!)
# ---------------------------------------------------------------------------

def build_acb_governance_pdf(
    tabs_payload: list[tuple[str, str, dict[str, Any]]],
    *,
    financial_year: str = "FY 2026-27",
    quarter: str = "Q3",
) -> bytes:
    """Generate a crisp Landscape A4 ACB Governance Board Pack PDF via ReportLab Platypus."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    navy = colors.HexColor("#0F2540")
    light_bg = colors.HexColor("#F8FAFC")
    border = colors.HexColor("#CBD5E1")

    reg_font, bold_font = _register_pdf_unicode_fonts()
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=14 * mm)
    styles = getSampleStyleSheet()
    kicker = ParagraphStyle("gk", parent=styles["Normal"], fontName=bold_font, fontSize=8, textColor=navy, leading=10, spaceAfter=2)
    h1 = ParagraphStyle("gh1", parent=styles["Heading1"], fontName=bold_font, fontSize=16, textColor=navy, leading=20, spaceAfter=4)
    h2 = ParagraphStyle("gh2", parent=styles["Heading2"], fontName=bold_font, fontSize=11, textColor=navy, leading=14, spaceBefore=6, spaceAfter=4)
    cell_style = ParagraphStyle("gc", parent=styles["Normal"], fontName=reg_font, fontSize=8.5, textColor=colors.black, leading=11, wordWrap="CJK")
    hdr_style = ParagraphStyle("gh", parent=styles["Normal"], fontSize=8.5, textColor=colors.white, fontName=bold_font, leading=11)

    issued_ist = format_ist(utc_now())
    story: list[Any] = [
        Spacer(1, 35 * mm),
        Paragraph("PRAMAAN · AUDIT COMMITTEE OF THE BOARD", kicker),
        Paragraph(f"ACB Governance Board Pack — {quarter} {financial_year}", h1),
        Paragraph(_safe(f"Live PostgreSQL Metrics  |  Strictly H / M / L Rating Scale  |  Generated {issued_ist} IST"), cell_style),
        PageBreak(),
    ]

    for idx, (tab_key, tab_title, data) in enumerate(tabs_payload):
        story.append(Paragraph(f"SECTION {tab_key} · {quarter} {financial_year}", kicker))
        story.append(Paragraph(_safe(f"{tab_key} — {tab_title}"), h1))
        kpis, tables = _flatten_metrics(data)

        # Add crisp ReportLab vector bar chart for numeric KPIs (Decimal only)
        from decimal import Decimal, InvalidOperation

        from reportlab.graphics.charts.barcharts import VerticalBarChart
        from reportlab.graphics.shapes import Drawing

        pdf_num_kpis: list[tuple[str, Decimal]] = []
        for mk, mv in kpis:
            try:
                pdf_num_kpis.append((mk[:16], Decimal(str(mv).replace(",", ""))))
            except (InvalidOperation, ValueError):
                continue
        if len(pdf_num_kpis) >= 2:
            d = Drawing(520, 125)
            bc = VerticalBarChart()
            bc.x = 30
            bc.y = 24
            bc.height = 88
            bc.width = 460
            bc.data = [[float(x[1]) for x in pdf_num_kpis[:6]]]
            bc.categoryAxis.categoryNames = [x[0] for x in pdf_num_kpis[:6]]
            bc.categoryAxis.labels.fontSize = 7
            bc.valueAxis.valueMin = 0
            bc.bars[0].fillColor = navy
            d.add(bc)
            story.append(d)
            story.append(Spacer(1, 3 * mm))

        if kpis:
            rows = [[Paragraph("Metric", hdr_style), Paragraph("Value", hdr_style)]]
            for mk, mv in kpis[:14]:
                rows.append([Paragraph(_safe(mk), cell_style), Paragraph(_safe(mv), cell_style)])
            t = Table(rows, colWidths=[110 * mm, 155 * mm])
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_bg]),
                ("GRID", (0, 0), (-1, -1), 0.4, border),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ]))
            story.append(t)
            story.append(Spacer(1, 5 * mm))

        for sec_title, tbl_rows in tables[:2]:
            if not tbl_rows:
                continue
            cols = list(tbl_rows[0].keys())[:6]
            story.append(Paragraph(_safe(sec_title), h2))
            data_rows = [[Paragraph(_safe(_human_label(c)), hdr_style) for c in cols]]
            for r in tbl_rows[:12]:
                data_rows.append([Paragraph(_safe(r.get(c, "—")), cell_style) for c in cols])
            cw = (265 * mm) / len(cols)
            st = Table(data_rows, colWidths=[cw] * len(cols))
            st.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_bg]),
                ("GRID", (0, 0), (-1, -1), 0.4, border),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(st)
            story.append(Spacer(1, 4 * mm))

        if idx < len(tabs_payload) - 1:
            story.append(PageBreak())

    doc.build(story)
    return buf.getvalue()


def build_audit_report_pdf(audit_data: dict) -> bytes:
    """Generate a styled A4 Internal Audit Report PDF via ReportLab Platypus (zero truncation)."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    navy = colors.HexColor("#0F2540")
    slate = colors.HexColor("#334155")
    light_bg = colors.HexColor("#F8FAFC")
    border = colors.HexColor("#CBD5E1")

    reg_font, bold_font = _register_pdf_unicode_fonts()
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm)
    styles = getSampleStyleSheet()
    kicker = ParagraphStyle("ak", parent=styles["Normal"], fontName=bold_font, fontSize=8, textColor=navy, leading=10, spaceAfter=2)
    h1 = ParagraphStyle("ah1", parent=styles["Heading1"], fontName=bold_font, fontSize=15, textColor=navy, leading=19, spaceAfter=6)
    h2 = ParagraphStyle("ah2", parent=styles["Heading2"], fontName=bold_font, fontSize=10.5, textColor=navy, leading=13, spaceBefore=8, spaceAfter=4)
    lbl = ParagraphStyle("al", parent=styles["Normal"], fontSize=8.5, textColor=slate, fontName=bold_font, leading=11)
    val = ParagraphStyle("av", parent=styles["Normal"], fontName=reg_font, fontSize=8.5, textColor=colors.black, leading=11, wordWrap="CJK")

    story: list[Any] = [
        Paragraph("PRAMAAN · INTERNAL AUDIT REPORT", kicker),
        Paragraph(_safe(f"{audit_data.get('display_id', 'AUD')} — {audit_data.get('audit_title', '')}"), h1),
    ]
    meta = [
        [Paragraph("Entity", lbl), Paragraph(_safe(audit_data.get("entity_name", "N/A")), val)],
        [Paragraph("Control Health Score", lbl), Paragraph(_safe(f"{audit_data.get('control_health_score', 'N/A')} / 100.00"), val)],
        [Paragraph("Report Rating (H/M/L)", lbl), Paragraph(_safe(audit_data.get("report_rating", "DRAFT")), val)],
        [Paragraph("Total Observations", lbl), Paragraph(str(len(audit_data.get("observations", []))), val)],
        [Paragraph("Generated (IST)", lbl), Paragraph(format_ist(utc_now()), val)],
    ]
    mt = Table(meta, colWidths=[50 * mm, 130 * mm])
    mt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), light_bg),
        ("GRID", (0, 0), (-1, -1), 0.4, border),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(mt)
    story.append(Spacer(1, 5 * mm))

    for obs in audit_data.get("observations", []):
        story.append(Paragraph(_safe(f"{obs.get('display_id', '')} [{obs.get('severity', '')}] — {obs.get('title', '')}"), h2))
        orows = []
        for label_txt, key in (
            ("Observation", "criteria_condition"),
            ("Risk", "risk_statement"),
            ("Impact", "impact_summary"),
            ("RCA", "rca_summary"),
            ("Recommendation", "recommendation"),
        ):
            orows.append([Paragraph(label_txt, lbl), Paragraph(_safe(obs.get(key, "")), val)])
        ot = Table(orows, colWidths=[38 * mm, 142 * mm])
        ot.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), light_bg),
            ("GRID", (0, 0), (-1, -1), 0.4, border),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(ot)
        story.append(Spacer(1, 3 * mm))

    doc.build(story)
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
