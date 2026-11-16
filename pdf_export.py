"""Generate a real, downloadable PDF report without invoking browser printing."""

from __future__ import annotations

import html
import io
import os
import re
import sys
from datetime import datetime
from typing import Any


HERE = os.path.dirname(os.path.abspath(__file__))
VENDOR_DIR = os.path.join(HERE, "vendor")
if VENDOR_DIR not in sys.path:
    sys.path.insert(0, VENDOR_DIR)

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


FONT_NAME = "GaokaoCJK"


def _register_cjk_font() -> str:
    if FONT_NAME in pdfmetrics.getRegisteredFontNames():
        return FONT_NAME
    candidates = [
        os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "msyh.ttc"),
        os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "simhei.ttf"),
        os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "simsun.ttc"),
    ]
    for path in candidates:
        if not os.path.exists(path):
            continue
        try:
            pdfmetrics.registerFont(TTFont(FONT_NAME, path, subfontIndex=0))
            return FONT_NAME
        except Exception:
            continue
    return "Helvetica"


def _safe(value: Any) -> str:
    return html.escape(str(value if value not in (None, "") else "未填写"))


def _styles(font_name: str) -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "GaokaoTitle", parent=base["Title"], fontName=font_name,
            fontSize=23, leading=31, textColor=colors.HexColor("#0F172A"),
            alignment=TA_LEFT, spaceAfter=10, wordWrap="CJK",
        ),
        "subtitle": ParagraphStyle(
            "GaokaoSubtitle", parent=base["Normal"], fontName=font_name,
            fontSize=10, leading=16, textColor=colors.HexColor("#2563EB"),
            spaceAfter=5, wordWrap="CJK",
        ),
        "h2": ParagraphStyle(
            "GaokaoH2", parent=base["Heading2"], fontName=font_name,
            fontSize=15, leading=22, textColor=colors.HexColor("#0F172A"),
            spaceBefore=12, spaceAfter=7, keepWithNext=True, wordWrap="CJK",
        ),
        "h3": ParagraphStyle(
            "GaokaoH3", parent=base["Heading3"], fontName=font_name,
            fontSize=12, leading=18, textColor=colors.HexColor("#1E3A5F"),
            spaceBefore=8, spaceAfter=5, keepWithNext=True, wordWrap="CJK",
        ),
        "body": ParagraphStyle(
            "GaokaoBody", parent=base["BodyText"], fontName=font_name,
            fontSize=9.3, leading=15.5, textColor=colors.HexColor("#26364A"),
            spaceAfter=5, wordWrap="CJK",
        ),
        "bullet": ParagraphStyle(
            "GaokaoBullet", parent=base["BodyText"], fontName=font_name,
            fontSize=9.2, leading=15, leftIndent=12, firstLineIndent=-8,
            bulletIndent=2, textColor=colors.HexColor("#26364A"),
            spaceAfter=4, wordWrap="CJK",
        ),
        "small": ParagraphStyle(
            "GaokaoSmall", parent=base["BodyText"], fontName=font_name,
            fontSize=7.8, leading=12, textColor=colors.HexColor("#475569"),
            spaceAfter=3, wordWrap="CJK",
        ),
        "status": ParagraphStyle(
            "GaokaoStatus", parent=base["BodyText"], fontName=font_name,
            fontSize=9, leading=14, textColor=colors.HexColor("#92400E"),
            backColor=colors.HexColor("#FFFBEB"), borderColor=colors.HexColor("#F59E0B"),
            borderWidth=0.7, borderPadding=7, spaceAfter=12, wordWrap="CJK",
        ),
    }


def _table_block(rows: list[list[str]], styles: dict[str, ParagraphStyle], page_width: float):
    if not rows:
        return []
    header = rows[0]
    data = rows[1:]
    if len(header) >= 8:
        cards = []
        for row in data:
            pairs = []
            for index, label in enumerate(header):
                if index < len(row) and row[index]:
                    pairs.append(f"<b>{_safe(label)}：</b>{_safe(row[index])}")
            if pairs:
                cards.append(Paragraph("　｜　".join(pairs), styles["small"]))
        return cards

    width = page_width / max(len(header), 1)
    table_rows = [
        [Paragraph(f"<b>{_safe(cell)}</b>", styles["small"]) for cell in header]
    ]
    for row in data:
        padded = row + [""] * (len(header) - len(row))
        table_rows.append([Paragraph(_safe(cell), styles["small"]) for cell in padded[:len(header)]])
    table = Table(table_rows, colWidths=[width] * len(header), repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAF2FF")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#173B68")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D8E3EF")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return [table, Spacer(1, 5)]


def _parse_report(report_text: str, styles: dict[str, ParagraphStyle], page_width: float):
    story = []
    lines = str(report_text or "").splitlines()
    index = 0
    while index < len(lines):
        raw = lines[index].strip()
        if not raw:
            story.append(Spacer(1, 3))
            index += 1
            continue
        if raw.startswith("|") and raw.endswith("|"):
            table_lines = []
            while index < len(lines):
                current = lines[index].strip()
                if not (current.startswith("|") and current.endswith("|")):
                    break
                cells = [cell.strip() for cell in current.strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", cell or "") for cell in cells):
                    table_lines.append(cells)
                index += 1
            story.extend(_table_block(table_lines, styles, page_width))
            continue
        if raw.startswith("# "):
            index += 1
            continue
        if raw.startswith("## "):
            story.append(Paragraph(_safe(raw[3:]), styles["h2"]))
        elif raw.startswith("### "):
            story.append(Paragraph(_safe(raw[4:]), styles["h3"]))
        elif raw.startswith("- "):
            story.append(Paragraph("• " + _safe(raw[2:]), styles["bullet"]))
        elif re.match(r"^\d+[.)]\s+", raw):
            story.append(Paragraph(_safe(raw), styles["bullet"]))
        else:
            story.append(Paragraph(_safe(raw), styles["body"]))
        index += 1
    return story


def generate_report_pdf(
    report_text: str,
    *,
    profile: dict[str, Any] | None = None,
    tier: str = "basic",
    draft: bool = True,
) -> bytes:
    if not str(report_text or "").strip():
        raise ValueError("report text required")
    profile = profile or {}
    font_name = _register_cjk_font()
    styles = _styles(font_name)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=15 * mm, leftMargin=15 * mm,
        topMargin=16 * mm, bottomMargin=16 * mm,
        title=f"高考志愿风险决策报告｜{'深度版' if tier == 'deep' else '基础版'}",
        author="高考志愿风险决策智能体",
    )
    page_width = A4[0] - doc.leftMargin - doc.rightMargin
    tier_label = "深度版" if tier == "deep" else "基础版"
    status_text = "核验草稿｜尚未通过交付审核" if draft else "可复核版本｜已通过系统交付审核"
    story = [
        Paragraph("高考志愿风险决策智能体", styles["subtitle"]),
        Paragraph(f"高考志愿风险决策报告｜{tier_label}", styles["title"]),
        Paragraph(_safe(status_text), styles["status"]),
    ]
    meta_data = [
        ["省份", _safe(profile.get("province")), "分数", _safe(profile.get("score"))],
        ["位次", _safe(profile.get("rank")), "报告档位", tier_label],
        ["目标专业", _safe(profile.get("major")), "生成时间", datetime.now().strftime("%Y-%m-%d %H:%M")],
    ]
    meta_rows = [[Paragraph(f"<b>{cell}</b>" if col % 2 == 0 else cell, styles["small"]) for col, cell in enumerate(row)] for row in meta_data]
    meta = Table(meta_rows, colWidths=[24 * mm, 58 * mm, 24 * mm, page_width - 106 * mm])
    meta.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F1F5F9")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D8E3EF")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.extend([meta, Spacer(1, 12), PageBreak()])
    story.extend(_parse_report(report_text, styles, page_width))

    def add_page_number(canvas, document):
        canvas.saveState()
        canvas.setFont(font_name, 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(15 * mm, 8 * mm, "高考志愿风险决策报告")
        canvas.drawRightString(A4[0] - 15 * mm, 8 * mm, f"第 {document.page} 页")
        canvas.restoreState()

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    return buffer.getvalue()

