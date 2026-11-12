"""API Request and Response schemas."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator
from src.models.profile import BaseProfile
from src.models.options import TailorOptions
from src.models.quality import QualityAuditResult


# Tailor endpoint schemas
class TailorRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    base_profile: Optional[BaseProfile] = Field(default=None, alias="base_profile")
    base_resume_text: Optional[str] = Field(default=None, alias="base_resume_text")
    base_resume_pdf_base64: Optional[str] = Field(default=None, alias="base_resume_pdf_base64")
    job_description: str = Field(alias="job_description")
    options: TailorOptions = Field(default_factory=TailorOptions)
    include_docx: bool = False

    @model_validator(mode="after")
    def check_at_least_one_profile_source(self) -> "TailorRequest":
        if not self.base_profile and not self.base_resume_text and not self.base_resume_pdf_base64:
            raise ValueError(
                "At least one candidate profile source must be provided: 'base_profile', 'base_resume_text', or 'base_resume_pdf_base64'."
            )
        return self


class TailorResponseData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    overall_quality_score: int = Field(alias="overall_quality_score")
    passed: bool
    page_count: int = Field(alias="page_count")
    iterations_required: int = Field(alias="iterations_required")
    evaluation_summary: str = Field(alias="evaluation_summary")
    audit_report: QualityAuditResult = Field(alias="audit_report")
    typst_markup: str = Field(alias="typst_markup")
    docx_base64: Optional[str] = None
    pdf_base64: str = Field(alias="pdf_base64")
    pdf_byte_size: int = Field(alias="pdf_byte_size")
    compilation_time_ms: float = Field(alias="compilation_time_ms")


class TailorResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    success: bool = True
    data: Optional[TailorResponseData] = None
    error: Optional[str] = None


# Compile-typst endpoint schemas
class CompileTypstRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    typst_markup: str = Field(alias="typst_markup")


class CompileTypstResponseData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    page_count: int = Field(alias="page_count")
    compilation_time_ms: float = Field(alias="compilation_time_ms")
    pdf_base64: str = Field(alias="pdf_base64")
    pdf_byte_size: int = Field(alias="pdf_byte_size")


class CompileTypstResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    success: bool = True
    data: Optional[CompileTypstResponseData] = None
    error: Optional[str] = None


# Inspect endpoint schemas
class InspectRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    typst_markup: str = Field(alias="typst_markup")
    job_description: str = Field(alias="job_description")
    page_target: int = Field(default=1, alias="page_target")


class InspectResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    success: bool = True
    data: Optional[QualityAuditResult] = None
    error: Optional[str] = None


# Models Discovery endpoint schemas
class TypstCompilerStatus(BaseModel):
    available: bool
    version: str


class ModelsDiscoveryResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    success: bool = True
    available_providers: List[str] = Field(alias="available_providers")
    roles: Dict[str, List[str]]
    default_configuration: Dict[str, str] = Field(alias="default_configuration")
    typst_compiler: TypstCompilerStatus = Field(alias="typst_compiler")


# Health check response
class HealthResponse(BaseModel):
    status: str = "ok"
    uptime_seconds: float
    typst_compiler: TypstCompilerStatus


# Structured Prompts Configuration Models
class PromptStageConfig(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    system_prompt: str = Field(description="System instructions for this agent stage")
    user_template: Optional[str] = Field(default=None, description="Optional custom user prompt template")


class PromptsConfig(BaseModel):
    extractor: Optional[PromptStageConfig] = None
    reference_writer: Optional[PromptStageConfig] = None
    model_config = ConfigDict(populate_by_name=True)

    strategist: PromptStageConfig = Field(description="Stage 1 Career Strategist prompt configuration")
    architect: PromptStageConfig = Field(description="Stage 2 Document Architect (Typst) prompt configuration")
    critic: PromptStageConfig = Field(description="Stage 4 Quality Critic (5-Pillar) prompt configuration")


class PromptsResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    success: bool = True
    prompts: PromptsConfig


class PromptsUpdateRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    prompts: PromptsConfig
