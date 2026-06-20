from __future__ import annotations

import re
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from docx.document import Document as DocxDocument
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table as DocxTable
from docx.text.paragraph import Paragraph as DocxParagraph
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


INPUT_DOCX = Path(r"D:\AI-Agent-Qa\output\documents\AI-Agent-Qa-updated.docx")
OUTPUT_PDF = Path(r"D:\AI-Agent-Qa\output\documents\AI-Agent-Qa-updated.pdf")
FONT_NAME = "STSong-Light"


def iter_block_items(parent):
    if isinstance(parent, DocxDocument):
        parent_elm = parent.element.body
    else:
        parent_elm = parent._tc

    for child in parent_elm.iterchildren():
        if isinstance(child, CT_P):
            yield DocxParagraph(child, parent)
        elif isinstance(child, CT_Tbl):
            yield DocxTable(child, parent)


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def para_markup(text: str) -> str:
    return escape(clean_text(text)).replace("\n", "<br/>")


def build_styles():
    pdfmetrics.registerFont(UnicodeCIDFont(FONT_NAME))
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "ReportTitle",
            parent=base["Title"],
            fontName=FONT_NAME,
            fontSize=22,
            leading=30,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#111827"),
            spaceAfter=12,
        ),
        "subtitle": ParagraphStyle(
            "ReportSubtitle",
            parent=base["BodyText"],
            fontName=FONT_NAME,
            fontSize=11,
            leading=17,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#374151"),
            spaceAfter=5,
        ),
        "h1": ParagraphStyle(
            "Heading1CN",
            parent=base["Heading1"],
            fontName=FONT_NAME,
            fontSize=15,
            leading=22,
            textColor=colors.HexColor("#1D4ED8"),
            spaceBefore=12,
            spaceAfter=8,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "Heading2CN",
            parent=base["Heading2"],
            fontName=FONT_NAME,
            fontSize=12.5,
            leading=18,
            textColor=colors.HexColor("#111827"),
            spaceBefore=8,
            spaceAfter=5,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "BodyCN",
            parent=base["BodyText"],
            fontName=FONT_NAME,
            fontSize=10.2,
            leading=16,
            firstLineIndent=18,
            alignment=TA_LEFT,
            textColor=colors.HexColor("#111827"),
            spaceAfter=6,
        ),
        "bullet": ParagraphStyle(
            "BulletCN",
            parent=base["BodyText"],
            fontName=FONT_NAME,
            fontSize=10.2,
            leading=16,
            leftIndent=14,
            firstLineIndent=0,
            textColor=colors.HexColor("#111827"),
            spaceAfter=5,
        ),
        "table": ParagraphStyle(
            "TableCN",
            parent=base["BodyText"],
            fontName=FONT_NAME,
            fontSize=8.6,
            leading=12,
            textColor=colors.HexColor("#111827"),
        ),
    }


def paragraph_flowable(text: str, index: int, styles):
    stripped = clean_text(text)
    if not stripped:
        return Spacer(1, 3)
    if index == 0:
        return Paragraph(para_markup(stripped), styles["title"])
    if index in (1, 2, 3):
        return Paragraph(para_markup(stripped), styles["subtitle"])
    if re.match(r"^\d+\.\s", stripped):
        return Paragraph(para_markup(stripped), styles["h1"])
    if re.match(r"^\d+\.\d+\s", stripped):
        return Paragraph(para_markup(stripped), styles["h2"])
    if stripped.startswith(("支持", "通过", "上传文档问答", "内置知识库问答", "模型评估结果", "项目说明")) and index < 75:
        return Paragraph("· " + para_markup(stripped), styles["bullet"])
    return Paragraph(para_markup(stripped), styles["body"])


def table_flowable(table: DocxTable, styles, available_width: float):
    data = []
    for row in table.rows:
        rendered_row = []
        for cell in row.cells:
            rendered_row.append(Paragraph(para_markup(cell.text), styles["table"]))
        data.append(rendered_row)

    column_count = len(data[0]) if data else 1
    if column_count == 2:
        col_widths = [available_width * 0.28, available_width * 0.72]
    elif column_count == 3:
        col_widths = [available_width * 0.20, available_width * 0.34, available_width * 0.46]
    elif column_count == 4:
        col_widths = [available_width * 0.22, available_width * 0.18, available_width * 0.18, available_width * 0.42]
    else:
        col_widths = [available_width / column_count for _ in range(column_count)]

    flowable = Table(data, colWidths=col_widths, repeatRows=1, hAlign="LEFT")
    flowable.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), FONT_NAME),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF2FF")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#111827")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return flowable


def draw_page(canvas, doc):
    canvas.saveState()
    width, _ = A4
    canvas.setFont(FONT_NAME, 8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(18 * mm, 12 * mm, "AI-Agent-Qa 多格式文档问答智能体")
    canvas.drawRightString(width - 18 * mm, 12 * mm, f"第 {canvas.getPageNumber()} 页")
    canvas.restoreState()


def build_pdf() -> None:
    docx = Document(INPUT_DOCX)
    OUTPUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    styles = build_styles()
    margin = 18 * mm
    pdf = SimpleDocTemplate(
        str(OUTPUT_PDF),
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
    )
    story = []
    paragraph_index = 0
    available_width = A4[0] - 2 * margin

    for block in iter_block_items(docx):
        if isinstance(block, DocxParagraph):
            text = block.text
            flowable = paragraph_flowable(text, paragraph_index, styles)
            story.append(flowable)
            paragraph_index += 1
            if paragraph_index == 4:
                story.append(Spacer(1, 8))
        elif isinstance(block, DocxTable):
            story.append(Spacer(1, 4))
            story.append(table_flowable(block, styles, available_width))
            story.append(Spacer(1, 8))

    pdf.build(story, onFirstPage=draw_page, onLaterPages=draw_page)
    print(f"saved={OUTPUT_PDF}")


if __name__ == "__main__":
    build_pdf()
