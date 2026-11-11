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
