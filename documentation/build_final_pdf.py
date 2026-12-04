#!/usr/bin/env python3
"""Render the generated DOCX report to a matching PDF with ReportLab.

The PDF is produced from documentation/Big_Data_Systems_Final_Report.docx so
the two deliverables carry the same text, tables, screenshots and appendices.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table as DocxTable
from docx.text.paragraph import Paragraph as DocxParagraph
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
DOCX = ROOT / "documentation" / "Big_Data_Systems_Final_Report.docx"
PDF = ROOT / "documentation" / "Big_Data_Systems_Final_Report.pdf"

MARGIN = 0.72 * inch
PAGE_W, PAGE_H = A4
AVAIL_W = PAGE_W - 2 * MARGIN

REPLACEMENTS = {
    "→": "->",
    "←": "<-",
    "—": "-",
    "–": "-",
    "·": "-",
    "•": "-",
    "€": "EUR",
    "≥": ">=",
    "≤": "<=",
    "×": "x",
    "’": "'",
    "‘": "'",
    "“": '"',
    "”": '"',
    "…": "...",
    "−": "-",
}


def safe(text: str) -> str:
    """Convert DOCX text to a Latin-1-safe, XML-escaped form."""
    text = str(text or "")
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    text = "".join(ch if ord(ch) < 256 else "-" for ch in text)
    return escape(text)


def make_styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "CoverTitle", parent=base["Title"], fontName="Helvetica-Bold",
            fontSize=22, leading=26, textColor=colors.HexColor("#1F4E79"),
            alignment=TA_CENTER, spaceAfter=12,
        ),
        "subtitle": ParagraphStyle(
            "CoverSubtitle", parent=base["Normal"], fontName="Helvetica",
            fontSize=12, leading=16, textColor=colors.HexColor("#5A6672"),
            alignment=TA_CENTER, spaceAfter=12,
        ),
        "h1": ParagraphStyle(
            "H1", parent=base["Heading1"], fontName="Helvetica-Bold",
            fontSize=15, leading=18, textColor=colors.HexColor("#1F4E79"),
            spaceBefore=12, spaceAfter=7,
        ),
        "h2": ParagraphStyle(
            "H2", parent=base["Heading2"], fontName="Helvetica-Bold",
            fontSize=12, leading=15, textColor=colors.HexColor("#1F4E79"),
            spaceBefore=9, spaceAfter=5,
        ),
        "h3": ParagraphStyle(
            "H3", parent=base["Heading3"], fontName="Helvetica-Bold",
            fontSize=10.5, leading=13, textColor=colors.HexColor("#1F4E79"),
            spaceBefore=7, spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "Body", parent=base["BodyText"], fontName="Helvetica",
            fontSize=9.1, leading=12.1, spaceAfter=5,
        ),
        "bullet": ParagraphStyle(
            "Bullet", parent=base["BodyText"], fontName="Helvetica",
            fontSize=9.1, leading=12.1, leftIndent=14,
            bulletIndent=4, spaceAfter=3,
        ),
        "code": ParagraphStyle(
            "Code", parent=base["BodyText"], fontName="Courier",
            fontSize=7.4, leading=9.0, leftIndent=8, rightIndent=4,
            backColor=colors.HexColor("#F2F4F7"), textColor=colors.HexColor("#24292F"),
            borderPadding=2, spaceBefore=0, spaceAfter=0,
        ),
        "caption": ParagraphStyle(
            "Caption", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=8.6, leading=11, alignment=TA_CENTER,
            textColor=colors.HexColor("#1F4E79"), spaceBefore=4, spaceAfter=3,
        ),
        "cell": ParagraphStyle(
            "Cell", parent=base["BodyText"], fontName="Helvetica",
            fontSize=7.8, leading=9.6, spaceAfter=0,
        ),
        "headcell": ParagraphStyle(
            "HeadCell", parent=base["BodyText"], fontName="Helvetica-Bold",
            fontSize=7.8, leading=9.6, textColor=colors.white, spaceAfter=0,
        ),
    }


def has_page_break(para: DocxParagraph) -> bool:
    for el in para._p.iter():
        if el.tag.endswith("}br") and el.get(qn("w:type")) == "page":
            return True
    return False


def is_code(para: DocxParagraph) -> bool:
    if any(run.font.name == "Courier New" for run in para.runs):
        return True
    return para.text.strip().startswith("# ")


def image_blobs(para: DocxParagraph, doc: Document) -> list[bytes]:
    blobs: list[bytes] = []
    for el in para._p.iter():
        if not el.tag.endswith("}blip"):
            continue
        rid = el.get(qn("r:embed"))
        if rid and rid in doc.part.rels:
            blobs.append(doc.part.rels[rid].target_part.blob)
    return blobs


def render_table(tbl: DocxTable, styles: dict) -> Table:
    rows: list[list[Paragraph]] = []
    for r_idx, row in enumerate(tbl.rows):
        row_cells: list[Paragraph] = []
        for cell in row.cells:
            st = styles["headcell"] if r_idx == 0 else styles["cell"]
            row_cells.append(Paragraph(safe(cell.text.strip()), st))
        rows.append(row_cells)

    n_cols = max(len(r) for r in rows) if rows else 1
    if n_cols == 2:
        widths = [1.85 * inch, AVAIL_W - 1.85 * inch]
    elif n_cols == 3:
        widths = [1.45 * inch, 2.35 * inch, AVAIL_W - 3.8 * inch]
    elif n_cols == 4:
        widths = [1.25 * inch, 1.55 * inch, 1.75 * inch, AVAIL_W - 4.55 * inch]
    elif n_cols == 5:
        widths = [0.75 * inch, 1.15 * inch, 1.35 * inch, 1.75 * inch,
                  AVAIL_W - 5.0 * inch]
    else:
        each = AVAIL_W / n_cols
        widths = [each] * n_cols

    table = Table(rows, colWidths=widths, repeatRows=1, hAlign="CENTER")
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#AAB8C6")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#EEF3F8")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return table


def add_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#5A6672"))
    canvas.drawCentredString(
        PAGE_W / 2, 0.38 * inch,
        "Big Data Systems - Final Project Report   |   Page %d" % doc.page,
    )
    canvas.restoreState()


def build() -> None:
    if not DOCX.exists():
        raise FileNotFoundError(DOCX)

    docx = Document(DOCX)
    styles = make_styles()
    story = []

    for child in docx.element.body.iterchildren():
        if child.tag.endswith("}p"):
            para = DocxParagraph(child, docx)
            text = para.text.strip()

            if has_page_break(para):
                story.append(PageBreak())

            for blob in image_blobs(para, docx):
                img = Image(BytesIO(blob))
                scale = min(AVAIL_W / img.imageWidth, 3.35 * inch / img.imageHeight, 1.0)
                img.drawWidth = img.imageWidth * scale
                img.drawHeight = img.imageHeight * scale
                img.hAlign = "CENTER"
                story.append(img)

            if not text:
                if not image_blobs(para, docx):
                    story.append(Spacer(1, 4))
                continue

            style_name = para.style.name
            if text in {"BIG DATA SYSTEMS", "Final Project Report"}:
                story.append(Paragraph(safe(text), styles["title"]))
            elif text.startswith("Five Big-Data Activities"):
                story.append(Paragraph(safe(text), styles["subtitle"]))
            elif style_name == "Heading 1":
                story.append(Paragraph(safe(text), styles["h1"]))
            elif style_name == "Heading 2":
                story.append(Paragraph(safe(text), styles["h2"]))
            elif style_name == "Heading 3":
                story.append(Paragraph(safe(text), styles["h3"]))
            elif is_code(para):
                story.append(Paragraph(safe(para.text).replace("\n", "<br/>"), styles["code"]))
            elif style_name == "List Bullet":
                story.append(Paragraph(safe(text), styles["bullet"], bulletText="-"))
            elif style_name == "List Number":
                story.append(Paragraph(safe(text), styles["bullet"], bulletText="-"))
            elif text.startswith("Figure "):
                story.append(Paragraph(safe(text), styles["caption"]))
            else:
                story.append(Paragraph(safe(text), styles["body"]))

        elif child.tag.endswith("}tbl"):
            story.append(render_table(DocxTable(child, docx), styles))
            story.append(Spacer(1, 6))

    template = BaseDocTemplate(
        str(PDF), pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=0.62 * inch, bottomMargin=0.62 * inch,
        title="Big Data Systems - Final Project Report",
        author="Big Data Systems Project",
    )
    frame = Frame(
        MARGIN, 0.62 * inch, AVAIL_W,
        PAGE_H - 1.24 * inch, id="main",
        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
    )
    template.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=add_footer)])
    template.build(story)

    pages = len(PdfReader(str(PDF)).pages)
    print(f"[build_final_pdf] wrote {PDF} ({PDF.stat().st_size:,} bytes, {pages} pages)")


if __name__ == "__main__":
    build()
