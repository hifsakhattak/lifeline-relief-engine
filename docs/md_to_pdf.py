"""Render approach.md to approach_note.pdf (A4) with reportlab.

    python docs/md_to_pdf.py approach.md approach_note.pdf

Supports what approach.md uses: '#' and '##' headings, paragraphs, '- ' bullets,
**bold**, `code` and pipe tables.
"""
import re
import sys

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

BODY = ParagraphStyle("b", fontName="Helvetica", fontSize=9.7, leading=12.3, spaceAfter=3.4)
BULLET = ParagraphStyle("bl", parent=BODY, leftIndent=9, bulletIndent=1, spaceAfter=1.6)
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=12.5, leading=15, spaceAfter=3)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=10.8, leading=13, spaceBefore=6,
                    spaceAfter=2, textColor=colors.HexColor("#1F4E79"))
CELL = ParagraphStyle("c", fontName="Helvetica", fontSize=8.9, leading=10.8)
HEAD = ParagraphStyle("hd", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)


def inline(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r"<font face='Courier'>\1</font>", t)
    return t


def table(rows, width):
    n = len(rows[0])
    widths = {4: [0.17, 0.33, 0.28, 0.22], 3: [0.13, 0.435, 0.435]}[n]
    data = [[Paragraph(inline(c), HEAD) for c in rows[0]]] + \
           [[Paragraph(inline(c), CELL) for c in r] for r in rows[1:]]
    t = Table(data, colWidths=[width * w for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#8A9BB0")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EEF3F8")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 1.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.6)]))
    return t


def main(src, dst):
    doc = SimpleDocTemplate(dst, pagesize=A4, leftMargin=13 * mm, rightMargin=13 * mm,
                            topMargin=10 * mm, bottomMargin=9 * mm, title="Approach note, group 65")
    story, rows = [], []
    with open(src, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    for line in lines + [""]:
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(re.fullmatch(r"-+", c) for c in cells):
                rows.append(cells)
            continue
        if rows:
            story.append(table(rows, doc.width))
            rows = []
        if not line.strip():
            continue
        if line.startswith("## "):
            story.append(Paragraph(inline(line[3:]), H2))
        elif line.startswith("# "):
            story.append(Paragraph(inline(line[2:]), H1))
        elif line.startswith("- "):
            story.append(Paragraph(inline(line[2:]), BULLET, bulletText="•"))
        else:
            story.append(Paragraph(inline(line), BODY))
    doc.build(story)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
