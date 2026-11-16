import pytest
from src.compiler.typst_compiler import TypstCompiler


@pytest.mark.asyncio
async def test_compiler_version_and_availability():
    compiler = TypstCompiler()
    assert compiler.is_available() is True
    version = compiler.get_version()
    assert version != "unknown"
    assert len(version) > 0


@pytest.mark.asyncio
async def test_compile_valid_single_page():
    compiler = TypstCompiler()
    markup = (
        '#set page(paper: "us-letter", margin: 1.5cm)\n'
        '#text(size: 14pt, weight: "bold")[Alex Morgan]\n'
        '#v(5pt)\n'
        'Senior Software Engineer\n'
    )
    result = await compiler.compile(markup)
    assert result.success is True
    assert result.page_count == 1
    assert len(result.pdf_bytes) > 0
    assert result.compilation_time_ms > 0
    assert result.diagnostic is not None
    assert result.diagnostic.has_errors is False
    assert result.diagnostic.rendered_page_count == 1


@pytest.mark.asyncio
async def test_compile_two_pages():
    compiler = TypstCompiler()
    markup = (
        '#set page(paper: "us-letter", margin: 1.5cm)\n'
        'First Page Content\n'
        '#pagebreak()\n'
        'Second Page Content\n'
    )
    result = await compiler.compile(markup)
    assert result.success is True
    assert result.page_count == 2
    assert result.diagnostic.rendered_page_count == 2


@pytest.mark.asyncio
async def test_compile_syntax_error():
    compiler = TypstCompiler()
    markup = '#non_existent_func_xyz()'
    result = await compiler.compile(markup)
    assert result.success is False
    assert result.page_count == 0
    assert len(result.pdf_bytes) == 0
    assert "non_existent_func_xyz" in result.stderr
    assert result.diagnostic.has_errors is True


def test_register_fonts_and_render_docx_without_windows_fonts(monkeypatch, tmp_path):
    """Missing TTF directories must fall back to Times-Roman and render DOCX cleanly."""
    from types import SimpleNamespace
    from src.compiler.reference_layout import register_fonts, render_docx, separate_date

    missing_dir = tmp_path / "nonexistent-fonts"
    monkeypatch.setenv("CV_FONT_DIR", str(missing_dir))
    assert register_fonts() == ("Times-Roman", "Times-Bold")
    assert isinstance(separate_date("QA Lead @ ", "Acme Corp | Remote", "Jan 2022 - Present"), bool)

    facts = SimpleNamespace(
        name="Alex Candidate",
        headline="QA Automation Engineer",
        contact="alex@example.com | 555-0100",
        education=["B.S. Computer Science"],
        positions=[
            SimpleNamespace(
                title="Senior QA Engineer",
                employer="Acme Corp",
                location="Remote",
                dates="Jan 2022 - Present",
            )
        ],
    )
    content = SimpleNamespace(
        summary=["Led end-to-end test automation across microservices."],
        skills=[SimpleNamespace(category="Testing", skills="Playwright, Pytest, Selenium")],
        experience=[["Reduced regression runtime by 60% using parallel Playwright suites."]],
    )
    docx_bytes = render_docx(facts, content)
    assert docx_bytes[:2] == b"PK"
    assert len(docx_bytes) > 500


@pytest.mark.asyncio
async def test_fit_typst_layout_compacts_sparse_trailing_page():
    """Sparse 3rd-page overflow must be compacted cleanly into 2 well-filled pages."""
    from types import SimpleNamespace
    from src.compiler.reference_layout import DEFAULT_LAYOUT, fit_typst_layout, measure_last_page_fill, render_typst

    facts = SimpleNamespace(
        name="Madhu Candidate",
        headline="Senior Software Engineer",
        contact="(667) 452-0364 | madhu@example.com",
        education=["M.S. in Computer Science | Trine University"],
        positions=[
            SimpleNamespace(title=f"Senior QA Engineer {i}", employer=f"Enterprise Corp {i}", location="Remote", dates="Jan 2020 - Present")
            for i in range(4)
        ],
    )
    bullet = (
        "Architected automated API, Kafka messaging, and SQL validation suites across distributed financial systems, "
        "improving release stability and accelerating regression verification across staging and production."
    )
    content = SimpleNamespace(
        summary=[f"Summary item {i}: {bullet}" for i in range(9)],
        skills=[SimpleNamespace(category=f"Category {i}", skills="Python, Playwright, Pytest, Kafka, PostgreSQL, AWS, Docker") for i in range(5)],
        experience=[[f"Role {r} bullet {i}: {bullet}" for i in range(10)] for r in range(4)],
    )

    compiler = TypstCompiler()
    base_compiled = await compiler.compile(render_typst(facts, content, DEFAULT_LAYOUT))
    assert base_compiled.page_count == 3
    assert measure_last_page_fill(base_compiled.pdf_bytes, DEFAULT_LAYOUT) < 0.72

    chosen_layout, _markup, chosen_compiled = await fit_typst_layout(facts, content, compiler)
    assert chosen_compiled.page_count == 2
    assert measure_last_page_fill(chosen_compiled.pdf_bytes, chosen_layout) >= 0.72
    assert chosen_layout.font_size < DEFAULT_LAYOUT.font_size


@pytest.mark.asyncio
async def test_fit_typst_layout_keeps_default_for_single_page():
    from types import SimpleNamespace
    from src.compiler.reference_layout import DEFAULT_LAYOUT, fit_typst_layout

    facts = SimpleNamespace(
        name="Alex Morgan",
        headline="Software Engineer",
        contact="alex@example.com",
        education=[],
        positions=[SimpleNamespace(title="Engineer", employer="Acme", location="", dates="2022 - Present")],
    )
    content = SimpleNamespace(
        summary=["Built reliable backend APIs."],
        skills=[SimpleNamespace(category="Languages", skills="Python, Go")],
        experience=[["Reduced API tail latency cleanly across distributed endpoints."]],
    )
    chosen_layout, _markup, chosen_compiled = await fit_typst_layout(facts, content, TypstCompiler())
    assert chosen_compiled.page_count == 1
    assert chosen_layout == DEFAULT_LAYOUT
