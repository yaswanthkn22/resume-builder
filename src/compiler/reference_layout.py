"""Fixed reference layout for the two download formats."""

import io
import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from pypdf import PdfReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

WIDTH, HEIGHT = 612, 792
MARGIN = 28.8
TOP, BOTTOM = 35.5, 39.6
LEADING = 13.1
INDENT = 18
TEXT_WIDTH = WIDTH - 2 * MARGIN
MIN_LAST_PAGE_FILL = 0.72


@dataclass(frozen=True)
class LayoutSpec:
    """Typographic and page-margin parameters shared by Typst and DOCX renderers."""

    font_size: float = 11.0
    name_size: float = 12.0
    typst_leading: float = 5.9
    docx_leading: float = LEADING
    inset_top: float = 3.0
    inset_bottom: float = 2.6
    margin_x: float = MARGIN
    margin_top: float = TOP
    margin_bottom: float = BOTTOM
    heading_first_above: float = 11.4
    heading_above: float = 6.4
    heading_below: float = 3.15
    name_below: float = 2.85
    role_above: float = 4.0
    role_below: float = 1.4

    @property
    def text_width(self) -> float:
        return WIDTH - 2 * self.margin_x


DEFAULT_LAYOUT = LayoutSpec()

# Ordered from highest readability to compact fits; only adopted when a tighter
# preset strictly reduces total page count instead of stranding sparse tail text.
LAYOUT_PRESETS: tuple[LayoutSpec, ...] = (
    DEFAULT_LAYOUT,
    LayoutSpec(
        font_size=10.75,
        name_size=11.75,
        typst_leading=5.2,
        docx_leading=12.4,
        inset_top=2.4,
        inset_bottom=2.1,
        margin_x=28.8,
        margin_top=33.0,
        margin_bottom=34.0,
        heading_first_above=10.0,
        heading_above=5.8,
        heading_below=2.8,
        name_below=2.4,
        role_above=3.4,
        role_below=1.2,
    ),
    LayoutSpec(
        font_size=10.5,
        name_size=11.5,
        typst_leading=4.8,
        docx_leading=11.9,
        inset_top=2.0,
        inset_bottom=1.8,
        margin_x=28.8,
        margin_top=32.0,
        margin_bottom=32.0,
        heading_first_above=9.0,
        heading_above=5.2,
        heading_below=2.4,
        name_below=2.0,
        role_above=3.0,
        role_below=1.0,
    ),
    LayoutSpec(
        font_size=10.0,
        name_size=11.0,
        typst_leading=4.2,
        docx_leading=11.3,
        inset_top=1.5,
        inset_bottom=1.4,
        margin_x=27.0,
        margin_top=28.5,
        margin_bottom=28.5,
        heading_first_above=8.0,
        heading_above=4.6,
        heading_below=2.0,
        name_below=1.8,
        role_above=2.6,
        role_below=0.9,
    ),
    LayoutSpec(
        font_size=9.75,
        name_size=10.75,
        typst_leading=3.8,
        docx_leading=10.8,
        inset_top=1.2,
        inset_bottom=1.1,
        margin_x=26.0,
        margin_top=26.0,
        margin_bottom=26.0,
        heading_first_above=7.0,
        heading_above=4.0,
        heading_below=1.8,
        name_below=1.6,
        role_above=2.2,
        role_below=0.8,
    ),
    LayoutSpec(
        font_size=9.5,
        name_size=10.5,
        typst_leading=3.5,
        docx_leading=10.4,
        inset_top=0.9,
        inset_bottom=0.9,
        margin_x=25.0,
        margin_top=24.0,
        margin_bottom=24.0,
        heading_first_above=6.5,
        heading_above=3.6,
        heading_below=1.6,
        name_below=1.4,
        role_above=2.0,
        role_below=0.7,
    ),
)


_FONT_PAIRS = (
    ("times.ttf", "timesbd.ttf"),
    ("Times New Roman.ttf", "Times New Roman Bold.ttf"),
    ("LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf"),
    ("DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf"),
)


def _candidate_font_dirs(custom_dir: str) -> list[Path]:
    """Return ordered font directories to probe for serif TTF pairs."""
    if custom_dir:
        return [Path(custom_dir)]
    dirs = [
        Path(os.getenv("WINDIR", r"C:\Windows")) / "Fonts",
        Path("/usr/share/fonts/truetype/msttcorefonts"),
        Path("/usr/share/fonts/truetype/liberation"),
        Path("/usr/share/fonts/truetype/liberation2"),
        Path("/usr/share/fonts/truetype/dejavu"),
        Path("/usr/share/fonts/liberation"),
    ]
    return [d for d in dirs if d.is_dir()]


@lru_cache(maxsize=8)
def _register_fonts_for_dir(custom_dir: str) -> tuple[str, str]:
    """Register Times-compatible TTFs when present, otherwise use PDF Times-Roman."""
    for directory in _candidate_font_dirs(custom_dir):
        for normal_file, bold_file in _FONT_PAIRS:
            normal_path = directory / normal_file
            bold_path = directory / bold_file
            if normal_path.is_file() and bold_path.is_file():
                pdfmetrics.registerFont(TTFont("CV Times", str(normal_path)))
                pdfmetrics.registerFont(TTFont("CV Times Bold", str(bold_path)))
                pdfmetrics.registerFontFamily("CV Times", normal="CV Times", bold="CV Times Bold")
                return "CV Times", "CV Times Bold"
    return "Times-Roman", "Times-Bold"


def register_fonts() -> tuple[str, str]:
    """Return the ReportLab (regular, bold) font names for layout width checks."""
    return _register_fonts_for_dir(os.getenv("CV_FONT_DIR", "").strip())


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


def row_spacing(kind, previous, layout: LayoutSpec = DEFAULT_LAYOUT):
    if kind == "heading":
        return (
            layout.heading_first_above if previous in {"contact", "name"} else layout.heading_above
        ), layout.heading_below
    if kind == "name":
        return 0, layout.name_below
    if kind == "role":
        return (layout.role_above if previous == "bullet" else 0), layout.role_below
    return 0, 0


def separate_date(bold, regular, dates, font_size: float = 11, text_width: float = TEXT_WIDTH):
    if not dates:
        return False
    normal_font, bold_font = register_fonts()
    width = (
        pdfmetrics.stringWidth(bold, bold_font, font_size)
        + pdfmetrics.stringWidth(regular, normal_font, font_size)
        + pdfmetrics.stringWidth(dates, bold_font, font_size)
    )
    return width + 12 > text_width


def render_typst(facts, content, layout: LayoutSpec = DEFAULT_LAYOUT):
    lines = [
        f'#set page(paper: "us-letter", margin: (x: {layout.margin_x}pt, top: {layout.margin_top}pt, bottom: {layout.margin_bottom}pt))',
        f'#set text(font: "Times New Roman", size: {layout.font_size}pt)',
        f'#set par(leading: {layout.typst_leading}pt, spacing: 0pt)',
    ]

    def literal(value):
        return json.dumps(value, ensure_ascii=False)

    previous = None
    for kind, bold, regular in rows(facts, content):
        before, after = row_spacing(kind, previous, layout)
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
            spans = f"#text(size: {layout.name_size}pt)[{spans}]"
        if dates:
            spans = f"#grid(columns: (1fr, auto), column-gutter: 8pt, [{spans}], [#strong({literal(dates)})])"
        sticky = "true" if kind in {"heading", "role"} else "false"
        lines.append(
            f"#block(above: {before}pt, below: {after}pt, "
            f"inset: (top: {layout.inset_top}pt, bottom: {layout.inset_bottom}pt), sticky: {sticky}, breakable: false)[{spans}]"
        )
        previous = kind
    return "\n".join(lines)


def measure_last_page_fill(pdf_bytes: bytes, layout: LayoutSpec = DEFAULT_LAYOUT) -> float:
    """Return fraction [0, 1] of the last PDF page height occupied by rendered text."""
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        if not reader.pages:
            return 1.0
        ys: list[float] = []

        def visitor(text, cm, tm, _font_dict, _font_size):
            if text and text.strip():
                effective_y = cm[1] * tm[4] + cm[3] * tm[5] + cm[5]
                ys.append(effective_y)

        reader.pages[-1].extract_text(visitor_text=visitor)
        if not ys:
            return 1.0
        usable_height = max(1.0, HEIGHT - layout.margin_top - layout.margin_bottom)
        occupied = HEIGHT - layout.margin_top - min(ys)
        return max(0.0, min(1.0, occupied / usable_height))
    except Exception:
        return 1.0


async def fit_typst_layout(facts, content, compiler, min_last_page_fill: float = MIN_LAST_PAGE_FILL):
    """Select the most readable LayoutSpec that avoids an underfilled trailing page."""
    base_layout = LAYOUT_PRESETS[0]
    best_markup = render_typst(facts, content, base_layout)
    best_compiled = await compiler.compile(best_markup)
    if not best_compiled.success or not best_compiled.pdf_bytes:
        return base_layout, best_markup, best_compiled

    if best_compiled.page_count <= 1:
        return base_layout, best_markup, best_compiled

    best_layout = base_layout
    best_fill = measure_last_page_fill(best_compiled.pdf_bytes, base_layout)
    if best_fill >= min_last_page_fill:
        return best_layout, best_markup, best_compiled

    for preset in LAYOUT_PRESETS[1:]:
        markup = render_typst(facts, content, preset)
        compiled = await compiler.compile(markup)
        if not compiled.success or not compiled.pdf_bytes:
            continue
        if compiled.page_count < best_compiled.page_count:
            fill = measure_last_page_fill(compiled.pdf_bytes, preset)
            best_layout, best_markup, best_compiled, best_fill = preset, markup, compiled, fill
            if best_compiled.page_count == 1 or best_fill >= min_last_page_fill:
                break

    return best_layout, best_markup, best_compiled


def render_docx(facts, content, layout: LayoutSpec = DEFAULT_LAYOUT):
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
    section.top_margin, section.bottom_margin = Pt(layout.margin_top), Pt(layout.margin_bottom)
    section.left_margin = section.right_margin = Pt(layout.margin_x)
    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(layout.font_size)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    normal.paragraph_format.line_spacing = Pt(layout.docx_leading)
    normal.paragraph_format.space_after = Pt(0)

    previous = None
    for kind, bold, regular in rows(facts, content):
        paragraph = document.add_paragraph()
        formatting = paragraph.paragraph_format
        before, after = row_spacing(kind, previous, layout)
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
            if separate_date(bold, regular, dates, layout.font_size, layout.text_width):
                date_paragraph = document.add_paragraph()
                date_paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                date_paragraph.paragraph_format.keep_with_next = True
                date_paragraph.add_run(dates).bold = True
            else:
                formatting.tab_stops.add_tab_stop(Pt(layout.text_width), WD_TAB_ALIGNMENT.RIGHT)
                paragraph.add_run("\t" + dates).bold = True
        if kind == "name":
            for run in paragraph.runs:
                run.font.size = Pt(layout.name_size)
        previous = kind
    output = io.BytesIO()
    document.save(output)
    return output.getvalue()
