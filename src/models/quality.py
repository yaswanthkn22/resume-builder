"""Quality evaluation and compiler diagnostic models."""

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class CheckStatus(str, Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"


class PillarEvaluation(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    score: int = Field(ge=0, le=25)
    status: CheckStatus
    feedback: str
    missing_elements: List[str] = Field(default_factory=list)


class CompilerDiagnostic(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    has_errors: bool = False
    returncode: int = 0
    stderr: str = ""
    rendered_page_count: int = 1
    compilation_time_ms: float = 0.0


class QualityAuditResult(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    overall_score: int = Field(ge=0, le=100)
    passed: bool
    ats_keyword_pillar: PillarEvaluation
    metric_density_pillar: PillarEvaluation
    human_tone_pillar: PillarEvaluation
    plausibility_pillar: PillarEvaluation
    page_budget_pillar: PillarEvaluation
    compiler_diagnostic: Optional[CompilerDiagnostic] = None
    critique_for_generator: str = Field(
        default="",
        description="Actionable prompt instructions for generator to fix failing items",
    )
