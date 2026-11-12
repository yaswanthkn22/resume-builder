"""Closed-Loop Self-Healing Resume Orchestration Pipeline."""

import io
import logging
from dataclasses import dataclass
from typing import Optional

from pypdf import PdfReader

from src.agents.architect import DocumentArchitectAgent
from src.agents.critic import QualityCriticAgent
from src.agents.strategist import CareerStrategistAgent
from src.compiler.typst_compiler import CompileResult, TypstCompiler
from src.models.options import TailorOptions
from src.models.profile import BaseProfile
from src.models.quality import CompilerDiagnostic, QualityAuditResult

logger = logging.getLogger(__name__)


@dataclass
class OrchestratorResult:
    typst_markup: str
    pdf_bytes: bytes
    audit_report: QualityAuditResult
    iterations_required: int
    compilation_time_ms: float
    page_count: int
    evaluation_summary: str
    docx_bytes: Optional[bytes] = None


class ResumeOrchestrator:
    """Orchestrates multi-stage resume synthesis with closed-loop self-healing."""

    def __init__(
        self,
        strategist: Optional[CareerStrategistAgent] = None,
        architect: Optional[DocumentArchitectAgent] = None,
        critic: Optional[QualityCriticAgent] = None,
        compiler: Optional[TypstCompiler] = None,
    ):
        self.strategist = strategist or CareerStrategistAgent()
        self.architect = architect or DocumentArchitectAgent()
        self.critic = critic or QualityCriticAgent()
        self.compiler = compiler or TypstCompiler()

    @staticmethod
    def extract_text_from_pdf(pdf_bytes: bytes) -> str:
        """Extracts UTF-8 plain text from a base resume PDF using pypdf."""
        reader = PdfReader(io.BytesIO(pdf_bytes))
        pages_text = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages_text).strip()

    async def run(
        self,
        base_profile: Optional[BaseProfile] = None,
        job_description: Optional[str] = None,
        resume_text: Optional[str] = None,
        resume_pdf_bytes: Optional[bytes] = None,
        options: Optional[TailorOptions] = None,
        *args,
        **kwargs,
    ) -> OrchestratorResult:
        """
        Executes the streamlined synthesis pipeline:
        1. Ingests candidate profile (BaseProfile JSON, raw text, or base resume PDF).
        2. Stage 1: Strategist crafts comprehensive, metric-dense content projecting candidate capabilities.
        3. Stage 2: Document Architect generates clean Typst markup.
        4. Stage 3: Typst compiler compiles to vector PDF in < 25ms.
        5. Stage 4: Quality Critic audits against 5-pillar rubric.
        6. Self-healing loop: Retries on compiler errors or low audit score.
        """
        # Handle positional parameter flexibility
        if isinstance(base_profile, str) and not job_description:
            job_description = base_profile
            base_profile = None

        opts = options or TailorOptions()
        pass_threshold = opts.pass_threshold
        max_retries = opts.max_retries

        # If PDF was supplied, extract plain text
        if resume_pdf_bytes and not resume_text:
            logger.info("Extracting candidate text from uploaded base resume PDF...")
            resume_text = self.extract_text_from_pdf(resume_pdf_bytes)

        # Stage 1: Career Strategist generates authoritative content
        logger.info("Stage 1: Generating comprehensive tailored content with Career Strategist...")
        strategic_content = await self.strategist.generate_strategy(
            job_description=job_description,
            base_profile=base_profile,
            resume_text=resume_text,
            options=opts,
        )

        critique: Optional[str] = None
        compiler_diag: Optional[CompilerDiagnostic] = None
        iterations = 0

        latest_markup = ""
        latest_compile_result: Optional[CompileResult] = None
        latest_audit: Optional[QualityAuditResult] = None

        for attempt in range(max_retries + 1):
            iterations += 1
            logger.info(f"Synthesis iteration {iterations}/{max_retries + 1}...")

            # Stage 2: Document Architect synthesizes fluid Typst markup
            latest_markup = await self.architect.generate_typst_markup(
                strategic_content=strategic_content,
                critique=critique,
                previous_compiler_error=compiler_diag.stderr if compiler_diag and compiler_diag.has_errors else None,
                options=opts,
            )

            # Stage 3: Fast Typst Compiler execution
            latest_compile_result = await self.compiler.compile(latest_markup)

            # Check for compiler syntax errors
            if not latest_compile_result.success:
                logger.warning(
                    f"Typst compilation failed on attempt {iterations}: {latest_compile_result.stderr}"
                )
                compiler_diag = latest_compile_result.diagnostic
                critique = (
                    f"Typst compiler error at line {latest_compile_result.line or 'unknown'}: "
                    f"{latest_compile_result.stderr}. Please fix the syntax."
                )
                if attempt < max_retries:
                    continue

            # Stage 4: Quality Critic evaluation
            latest_audit = await self.critic.audit(
                resume_content=strategic_content,
                job_description=job_description or "",
                typst_markup=latest_markup,
                rendered_pages=latest_compile_result.page_count,
                pass_threshold=pass_threshold,
                compiler_diagnostic=latest_compile_result.diagnostic,
                options=opts,
            )

            if latest_audit.passed and latest_audit.overall_score >= pass_threshold:
                logger.info(f"Quality audit passed on iteration {iterations} with score {latest_audit.overall_score}/100.")
                break

            # If not passed, prepare critique for next self-healing attempt
            critique = latest_audit.critique_for_generator or "Address quality deficiencies and improve technical alignment."
            compiler_diag = latest_compile_result.diagnostic
            logger.warning(
                f"Attempt {iterations} scored {latest_audit.overall_score}/100 (Threshold {pass_threshold}). Retrying with critique: {critique}"
            )

        # Fallback audit if last attempt failed compilation
        if latest_audit is None:
            latest_audit = self.critic._create_fallback_audit(
                rendered_pages=latest_compile_result.page_count if latest_compile_result else 0,
                target_pages=latest_compile_result.page_count if latest_compile_result else 1,
                typst_markup=latest_markup,
                job_description=job_description or "",
                pass_threshold=pass_threshold,
            )
            latest_audit.compiler_diagnostic = latest_compile_result.diagnostic if latest_compile_result else None

        evaluation_summary = (
            f"Evaluated across 5 pillars. Status: {'PASSED' if latest_audit.passed else 'FAILED'} "
            f"with score {latest_audit.overall_score}/100 across {iterations} iteration(s). "
            f"Rendered: {latest_compile_result.page_count if latest_compile_result else 0} page(s)."
        )

        return OrchestratorResult(
            typst_markup=latest_markup,
            pdf_bytes=latest_compile_result.pdf_bytes if latest_compile_result else b"",
            audit_report=latest_audit,
            iterations_required=iterations,
            compilation_time_ms=latest_compile_result.compilation_time_ms if latest_compile_result else 0.0,
            page_count=latest_compile_result.page_count if latest_compile_result else 0,
            evaluation_summary=evaluation_summary,
        )
