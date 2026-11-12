"""API endpoints router."""

import base64
import json
import secrets
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Security, UploadFile, status
from fastapi.security import APIKeyHeader

from src.agents.critic import QualityCriticAgent
from src.compiler.typst_compiler import TypstCompiler
from src.config import settings
from src.models.api import (
    CompileTypstRequest,
    CompileTypstResponse,
    CompileTypstResponseData,
    InspectRequest,
    InspectResponse,
    ModelsDiscoveryResponse,
    PromptsResponse,
    PromptsUpdateRequest,
    TailorRequest,
    TailorResponse,
    TailorResponseData,
    TypstCompilerStatus,
)
from src.models.options import StyleIntent, TailorOptions
from src.pipeline.orchestrator import ResumeOrchestrator
from src.pipeline.reference import ReferenceError, tailor_reference
from src.prompts.manager import PromptManager
from src.providers.factory import LLMProviderFactory

api_key_header = APIKeyHeader(name="X-Internal-API-Key", auto_error=False)


async def verify_internal_api_key(api_key: str = Security(api_key_header)) -> str:
    """Verifies internal service secret token in constant time."""
    if not api_key or not secrets.compare_digest(api_key, settings.INTERNAL_API_KEY):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Internal-API-Key header",
        )
    return api_key


router = APIRouter(prefix="/api/v1", dependencies=[Depends(verify_internal_api_key)])


async def run_reference(orchestrator, **kwargs):
    try:
        return await tailor_reference(orchestrator, **kwargs)
    except ReferenceError as error:
        raise HTTPException(status_code=error.status_code, detail=str(error)) from None


@router.post("/tailor", response_model=TailorResponse, response_model_exclude_none=True)
async def tailor_resume(payload: TailorRequest) -> TailorResponse:
    """
    Executes full 4-stage fluid resume synthesis, vector PDF compilation,
    and closed-loop 5-pillar quality audit.
    Accepts BaseProfile JSON, raw resume text, or Base64 PDF.
    """
    orchestrator = ResumeOrchestrator()

    pdf_bytes = None
    if payload.base_resume_pdf_base64:
        try:
            pdf_bytes = base64.b64decode(payload.base_resume_pdf_base64, validate=True)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid base64 encoding in 'base_resume_pdf_base64': {e}",
            )

    result = await run_reference(orchestrator,
        job_description=payload.job_description,
        base_profile=payload.base_profile,
        resume_text=payload.base_resume_text,
        resume_pdf_bytes=pdf_bytes,
        options=payload.options,
        include_docx=payload.include_docx,
    )

    pdf_b64 = base64.b64encode(result.pdf_bytes).decode("utf-8") if result.pdf_bytes else ""

    data = TailorResponseData(
        overall_quality_score=result.audit_report.overall_score,
        passed=result.audit_report.passed,
        page_count=result.page_count,
        iterations_required=result.iterations_required,
        evaluation_summary=result.evaluation_summary,
        audit_report=result.audit_report,
        typst_markup=result.typst_markup,
        pdf_base64=pdf_b64,
        docx_base64=base64.b64encode(result.docx_bytes).decode("ascii") if result.docx_bytes else None,
        pdf_byte_size=len(result.pdf_bytes),
        compilation_time_ms=result.compilation_time_ms,
    )

    return TailorResponse(success=True, data=data)


@router.post("/tailor-upload", response_model=TailorResponse, response_model_exclude_none=True)
async def tailor_resume_upload(
    resume_file: UploadFile = File(...),
    include_docx: bool = Form(False),
    job_description: str = Form(...),
    page_target: Optional[int] = Form(None),
    density: Optional[str] = Form(None),
    visual_tone: Optional[str] = Form(None),
    accent_color: Optional[str] = Form(None),
    pass_threshold: int = Form(85),
    max_retries: int = Form(2),
    strategist_provider: Optional[str] = Form(None),
    architect_provider: Optional[str] = Form(None),
    critic_provider: Optional[str] = Form(None),
) -> TailorResponse:
    """
    Multipart Form-Data endpoint allowing direct base resume PDF upload.
    """
    try:
        pdf_bytes = await resume_file.read(10 * 1024 * 1024 + 1)
    finally:
        await resume_file.close()

    style_intent = StyleIntent(
        density=density,
        visual_tone=visual_tone,
        accent_color=accent_color,
    )
    options = TailorOptions(
        page_target=page_target,
        style_intent=style_intent,
        pass_threshold=pass_threshold,
        max_retries=max_retries,
        strategist_provider=strategist_provider,
        architect_provider=architect_provider,
        critic_provider=critic_provider,
    )

    orchestrator = ResumeOrchestrator()
    result = await run_reference(orchestrator,
        job_description=job_description,
        resume_pdf_bytes=pdf_bytes,
        options=options,
        include_docx=include_docx,
    )

    pdf_b64 = base64.b64encode(result.pdf_bytes).decode("utf-8") if result.pdf_bytes else ""

    data = TailorResponseData(
        overall_quality_score=result.audit_report.overall_score,
        passed=result.audit_report.passed,
        page_count=result.page_count,
        iterations_required=result.iterations_required,
        evaluation_summary=result.evaluation_summary,
        audit_report=result.audit_report,
        typst_markup=result.typst_markup,
        pdf_base64=pdf_b64,
        docx_base64=base64.b64encode(result.docx_bytes).decode("ascii") if result.docx_bytes else None,
        pdf_byte_size=len(result.pdf_bytes),
        compilation_time_ms=result.compilation_time_ms,
    )

    return TailorResponse(success=True, data=data)


@router.post("/compile-typst", response_model=CompileTypstResponse)
async def compile_typst(payload: CompileTypstRequest) -> CompileTypstResponse:
    """
    Fast direct Typst compilation endpoint.
    Compiles raw Typst markup directly to PDF in < 25ms.
    """
    compiler = TypstCompiler()
    result = await compiler.compile(payload.typst_markup)

    if not result.success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Typst compilation failed: {result.stderr}",
        )

    pdf_b64 = base64.b64encode(result.pdf_bytes).decode("utf-8")

    data = CompileTypstResponseData(
        page_count=result.page_count,
        compilation_time_ms=result.compilation_time_ms,
        pdf_base64=pdf_b64,
        pdf_byte_size=len(result.pdf_bytes),
    )

    return CompileTypstResponse(success=True, data=data)


@router.post("/inspect", response_model=InspectResponse)
async def inspect_resume(payload: InspectRequest) -> InspectResponse:
    """
    Standalone Quality Inspector.
    Scores existing Typst markup against a JD with full 5-pillar breakdown.
    """
    compiler = TypstCompiler()
    compile_result = await compiler.compile(payload.typst_markup)

    critic = QualityCriticAgent()
    audit_report = await critic.audit(
        resume_content="Inspected Typst document",
        job_description=payload.job_description,
        typst_markup=payload.typst_markup,
        rendered_pages=compile_result.page_count,
        target_pages=payload.page_target,
        compiler_diagnostic=compile_result.diagnostic,
    )

    return InspectResponse(success=True, data=audit_report)


@router.get("/models", response_model=ModelsDiscoveryResponse)
async def list_models() -> ModelsDiscoveryResponse:
    """
    Lists registered LLM providers, model roles, default configs, and compiler health.
    """
    compiler = TypstCompiler()
    return ModelsDiscoveryResponse(
        success=True,
        available_providers=LLMProviderFactory.get_available_providers(),
        roles=LLMProviderFactory.get_roles_models(),
        default_configuration=LLMProviderFactory.get_default_configuration(),
        typst_compiler=TypstCompilerStatus(
            available=compiler.is_available(),
            version=compiler.get_version(),
        ),
    )


@router.get("/prompts", response_model=PromptsResponse)
async def get_prompts() -> PromptsResponse:
    """Returns dynamic prompt configurations for testing and inspection."""
    return PromptsResponse(success=True, prompts=PromptManager.get_all())


@router.put("/prompts", response_model=PromptsResponse)
async def update_prompts(payload: PromptsUpdateRequest) -> PromptsResponse:
    """Updates dynamic prompt configurations in prompts.json."""
    PromptManager.update_prompts(payload.prompts)
    return PromptsResponse(success=True, prompts=PromptManager.get_all())
