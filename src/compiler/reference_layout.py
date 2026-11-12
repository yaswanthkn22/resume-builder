"""Fixed reference layout for the two download formats."""

import io
import json
import os
from functools import lru_cache
from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

WIDTH, HEIGHT = 612, 792
MARGIN = 28.8
TOP, BOTTOM = 35.5, 39.6
LEADING = 13.1
INDENT = 18
TEXT_WIDTH = WIDTH - 2 * MARGIN


@lru_cache(maxsize=1)
def register_fonts():
    directory = Path(os.getenv("CV_FONT_DIR", str(Path(os.getenv("WINDIR", r"C:\Windows")) / "Fonts")))
    pdfmetrics.registerFont(TTFont("CV Times", str(directory / "times.ttf")))
    pdfmetrics.registerFont(TTFont("CV Times Bold", str(directory / "timesbd.ttf")))
    pdfmetrics.registerFontFamily("CV Times", normal="CV Times", bold="CV Times Bold")


def rows(facts, content):
    headline = f" — {facts.headline}" if facts.headline else ""
    yield "name", facts.name, headline
    if facts.contact:
        yield "contact", "", facts.contact
    yield "heading", "PROFESSIONAL SUMMARY:", ""
    for bullet in content.summary:
        yield "bullet", "", bullet
    if facts.education:
        yield "heading", "EDUCATION:", ""
        for entry in facts.education:
            yield "text", "", entry
    yield "heading", "TECHNICAL SKILLS:", ""
    for group in content.skills:
        yield "skill", group.category.rstrip(":") + ": ", group.skills
    yield "heading", "WORK EXPERIENCE:", ""
    for position, bullets in zip(facts.positions, content.experience):
        title = f"{position.title} @ "
        employer = position.employer
        if position.location:
            employer += f" | {position.location}"
        yield "role", title, (employer, position.dates)
        for bullet in bullets:
            yield "bullet", "", bullet


def row_spacing(kind, previous):
    if kind == "heading":
        return (11.4 if previous in {"contact", "name"} else 6.4), 3.15
    if kind == "name":
        return 0, 2.85
    if kind == "role":
        return (4 if previous == "bullet" else 0), 1.4
    return 0, 0


def separate_date(bold, regular, dates):
    if not dates:
        return False
    width = (
        pdfmetrics.stringWidth(bold, "CV Times Bold", 11)
        + pdfmetrics.stringWidth(regular, "CV Times", 11)
        + pdfmetrics.stringWidth(dates, "CV Times Bold", 11)
    )
    return width + 12 > TEXT_WIDTH


def render_typst(facts, content):
    lines = [
        '#set page(paper: "us-letter", margin: (x: 28.8pt, top: 35.5pt, bottom: 39.6pt))',
        '#set text(font: "Times New Roman", size: 11pt)',
        '#set par(leading: 5.9pt, spacing: 0pt)',
    ]

    def literal(value):
        return json.dumps(value, ensure_ascii=False)

    previous = None
    for kind, bold, regular in rows(facts, content):
        before, after = row_spacing(kind, previous)
        dates = ""
        if kind == "role":
            regular, dates = regular
        spans = f"#strong({literal(bold)})" if bold else ""
        spans += f"#text({literal(regular)})" if regular else ""
        if kind == "heading":
            spans = f"#block(width: 100%, stroke: (bottom: .65pt), inset: (bottom: 2pt))[{spans}]"
        if kind in {"bullet", "skill"}:
            spans = f"#list(indent: 0pt, body-indent: 14pt, [{spans}])"
        if kind == "name":
            spans = f"#text(size: 12pt)[{spans}]"
        if dates:
            spans = f"#grid(columns: (1fr, auto), column-gutter: 8pt, [{spans}], [#strong({literal(dates)})])"
        sticky = "true" if kind in {"heading", "role"} else "false"
        lines.append(
            f"#block(above: {before}pt, below: {after}pt, "
            f"inset: (top: 3pt, bottom: 2.6pt), sticky: {sticky}, breakable: false)[{spans}]"
        )
        previous = kind
    return "\n".join(lines)


def render_docx(facts, content):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    register_fonts()
    document = Document()
    document.core_properties.title = "Tailored CV"
    section = document.sections[0]
    section.page_width, section.page_height = Pt(WIDTH), Pt(HEIGHT)
    section.top_margin, section.bottom_margin = Pt(TOP), Pt(BOTTOM)
    section.left_margin = section.right_margin = Pt(MARGIN)
    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    normal.paragraph_format.line_spacing = Pt(LEADING)
    normal.paragraph_format.space_after = Pt(0)

    previous = None
    for kind, bold, regular in rows(facts, content):
        paragraph = document.add_paragraph()
        formatting = paragraph.paragraph_format
        before, after = row_spacing(kind, previous)
        formatting.space_before, formatting.space_after = Pt(before), Pt(after)
        formatting.keep_together = True
        formatting.keep_with_next = kind in {"name", "contact", "heading", "role"}
        if kind in {"bullet", "skill"}:
            formatting.left_indent = Pt(INDENT)
            formatting.first_line_indent = Pt(-INDENT)
            formatting.tab_stops.add_tab_stop(Pt(INDENT))
            paragraph.add_run("•\t")
        if kind == "bullet":
            formatting.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if kind == "heading":
            borders = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            for name, value in {"val": "single", "sz": "5", "color": "000000", "space": "1"}.items():
                bottom.set(qn(f"w:{name}"), value)
            borders.append(bottom)
            paragraph._p.get_or_add_pPr().append(borders)
        dates = ""
        if kind == "role":
            regular, dates = regular
        if bold:
            paragraph.add_run(bold).bold = True
        if regular:
            paragraph.add_run(regular)
        if dates:
            if separate_date(bold, regular, dates):
                date_paragraph = document.add_paragraph()
                date_paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                date_paragraph.paragraph_format.keep_with_next = True
                date_paragraph.add_run(dates).bold = True
            else:
                formatting.tab_stops.add_tab_stop(Pt(TEXT_WIDTH), WD_TAB_ALIGNMENT.RIGHT)
                paragraph.add_run("\t" + dates).bold = True
        if kind == "name":
            for run in paragraph.runs:
                run.font.size = Pt(12)
        previous = kind
    output = io.BytesIO()
    document.save(output)
    return output.getvalue()
