"""Deterministic Typst Compiler and Page Inspector Module."""

import io
import os
import re
import tempfile
import time
from dataclasses import dataclass
from typing import Optional

import typst
from pypdf import PdfReader

from src.models.quality import CompilerDiagnostic


@dataclass
class CompileResult:
    success: bool
    pdf_bytes: bytes
    page_count: int
    compilation_time_ms: float
    stderr: str = ""
    line: Optional[int] = None
    diagnostic: Optional[CompilerDiagnostic] = None


class TypstCompiler:
    """Compiles Typst markup to vector PDF and inspects layout and page metrics."""

    @staticmethod
    def get_version() -> str:
        """Returns the version of the installed Typst library."""
        try:
            return getattr(typst, "__version__", "unknown")
        except Exception:
            return "unknown"

    @staticmethod
    def is_available() -> bool:
        """Returns True if the Typst compilation engine is operational."""
        try:
            return typst is not None
        except Exception:
            return False

    async def compile(self, typst_markup: str) -> CompileResult:
        """
        Compiles the provided Typst source code to vector PDF in memory.
        Calculates exact rendered page count and captures diagnostics.
        """
        start_time = time.perf_counter()
        
        # Write to temporary file for the typst compiler
        temp_dir = tempfile.gettempdir()
        temp_path = os.path.join(temp_dir, f"resume_{os.getpid()}_{int(time.time() * 1000)}.typ")
        
        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                f.write(typst_markup)

            # Compile to PDF
            pdf_bytes, warnings = typst.compile_with_warnings(temp_path)
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

            # Determine rendered page count via pypdf
            reader = PdfReader(io.BytesIO(pdf_bytes))
            page_count = len(reader.pages)

            warning_text = "\n".join([str(w) for w in warnings]) if warnings else ""

            diagnostic = CompilerDiagnostic(
                has_errors=False,
                returncode=0,
                stderr=warning_text,
                rendered_page_count=page_count,
                compilation_time_ms=duration_ms,
            )

            return CompileResult(
                success=True,
                pdf_bytes=pdf_bytes,
                page_count=page_count,
                compilation_time_ms=duration_ms,
                stderr=warning_text,
                diagnostic=diagnostic,
            )

        except Exception as e:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            err_msg = str(e)

            # Try extracting error line number
            line_match = re.search(r"[:\s](\d+):(\d+)", err_msg)
            line_num = int(line_match.group(1)) if line_match else None

            diagnostic = CompilerDiagnostic(
                has_errors=True,
                returncode=1,
                stderr=err_msg,
                rendered_page_count=0,
                compilation_time_ms=duration_ms,
            )

            return CompileResult(
                success=False,
                pdf_bytes=b"",
                page_count=0,
                compilation_time_ms=duration_ms,
                stderr=err_msg,
                line=line_num,
                diagnostic=diagnostic,
            )

        finally:
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass
