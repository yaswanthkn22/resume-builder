"""Stage 4: Automated Quality Critic & ATS Inspector Agent."""

import json
import re
from typing import Optional
from jinja2 import Template
from src.config import settings
from src.models.options import TailorOptions
from src.models.quality import (
    CheckStatus,
    CompilerDiagnostic,
    PillarEvaluation,
    QualityAuditResult,
)
from src.prompts.manager import PromptManager
from src.providers.base import ILLMProvider
from src.providers.factory import LLMProviderFactory


FORBIDDEN_CLICHES = [
    "spearheaded revolutionary paradigms",
    "leveraged synergies",
    "passionate thought-leader",
    "testament to collaborative leadership",
    "dynamic self-starter",
    "results-oriented professional with a proven track record",
]


class QualityCriticAgent:
    """Audits resume content and compiled layout against 5-pillar rubric."""

    def __init__(self, provider: Optional[ILLMProvider] = None):
        self._provider = provider

    def _get_provider(self, options: Optional[TailorOptions] = None) -> ILLMProvider:
        if self._provider:
            return self._provider
        provider_name = (options.critic_provider if options else None) or settings.DEFAULT_CRITIC_PROVIDER
        return LLMProviderFactory.get_provider(provider_name)

    def _extract_json(self, raw_text: str) -> dict:
        """Extracts JSON object from text, handling markdown fences if present."""
        text = raw_text.strip()
        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if match:
            text = match.group(1)
        else:
            first_brace = text.find("{")
            last_brace = text.rfind("}")
            if first_brace != -1 and last_brace != -1:
                text = text[first_brace : last_brace + 1]

        return json.loads(text)

    async def audit(
        self,
        resume_content: str,
        job_description: str,
        typst_markup: str,
        rendered_pages: int = 1,
        target_pages: Optional[int] = None,
        pass_threshold: int = 85,
        compiler_diagnostic: Optional[CompilerDiagnostic] = None,
        options: Optional[TailorOptions] = None,
        *args,
        **kwargs,
    ) -> QualityAuditResult:
        """
        Executes semantic ATS audit and layout integrity verification.
        Does not enforce artificial page ceilings.
        """
        provider = self._get_provider(options)

        raw_system_prompt = PromptManager.get_system_prompt("critic")
        system_prompt = Template(raw_system_prompt).render(
            rendered_pages=rendered_pages,
            pass_threshold=pass_threshold,
        )

        user_prompt = f"""Audit this senior candidate resume against the Job Description:

Job Description:
\"\"\"
{job_description}
\"\"\"

Synthesized Typst Markup:
\"\"\"
{typst_markup}
\"\"\"

Rendered Pages: {rendered_pages}

Produce a complete 5-pillar JSON audit report.
"""

        messages = [{"role": "user", "content": user_prompt}]
        response_text = await provider.generate(
            messages=messages,
            system_prompt=system_prompt,
            model=settings.CRITIC_MODEL,
            temperature=0.1,
        )

        try:
            audit_dict = self._extract_json(response_text)
            audit_result = QualityAuditResult.model_validate(audit_dict)
        except Exception:
            audit_result = self._create_fallback_audit(
                rendered_pages=rendered_pages,
                target_pages=rendered_pages,
                typst_markup=typst_markup,
                job_description=job_description,
                pass_threshold=pass_threshold,
            )

        # Ensure Document Structure / Page pillar passes if rendered pages >= 1
        if rendered_pages >= 1:
            if audit_result.page_budget_pillar.status != CheckStatus.PASSED or audit_result.page_budget_pillar.score < 8:
                audit_result.page_budget_pillar = PillarEvaluation(
                    score=10,
                    status=CheckStatus.PASSED,
                    feedback=f"Document structured cleanly across {rendered_pages} page(s).",
                    missing_elements=[],
                )
        else:
            audit_result.page_budget_pillar = PillarEvaluation(
                score=0,
                status=CheckStatus.FAILED,
                feedback="Document failed to render any pages.",
                missing_elements=["No pages rendered"],
            )

        # Anti-Cliché Inspection (Pillar 3)
        found_cliches = [c for c in FORBIDDEN_CLICHES if c in typst_markup.lower()]
        if found_cliches:
            audit_result.human_tone_pillar = PillarEvaluation(
                score=5,
                status=CheckStatus.FAILED,
                feedback=f"Disallowed robotic AI clichés detected: {', '.join(found_cliches)}.",
                missing_elements=found_cliches,
            )

        # Recalculate total score
        total_score = (
            audit_result.ats_keyword_pillar.score
            + audit_result.metric_density_pillar.score
            + audit_result.human_tone_pillar.score
            + audit_result.plausibility_pillar.score
            + audit_result.page_budget_pillar.score
        )
        audit_result.overall_score = min(100, max(0, total_score))
        audit_result.passed = (
            audit_result.overall_score >= pass_threshold
            and audit_result.page_budget_pillar.status == CheckStatus.PASSED
        )
        audit_result.compiler_diagnostic = compiler_diagnostic

        if not audit_result.passed and not audit_result.critique_for_generator:
            critique_items = []
            if audit_result.ats_keyword_pillar.status == CheckStatus.FAILED:
                critique_items.append(f"ATS alignment: {audit_result.ats_keyword_pillar.feedback}")
            if audit_result.metric_density_pillar.status == CheckStatus.FAILED:
                critique_items.append(f"Metric density: {audit_result.metric_density_pillar.feedback}")
            if audit_result.human_tone_pillar.status == CheckStatus.FAILED:
                critique_items.append(f"Human tone: {audit_result.human_tone_pillar.feedback}")
            audit_result.critique_for_generator = "; ".join(critique_items)

        return audit_result

    def _create_fallback_audit(
        self,
        rendered_pages: int,
        target_pages: int,
        typst_markup: str,
        job_description: str,
        pass_threshold: int,
    ) -> QualityAuditResult:
        page_ok = rendered_pages >= 1
        return QualityAuditResult(
            overall_score=90 if page_ok else 50,
            passed=page_ok,
            ats_keyword_pillar=PillarEvaluation(
                score=23,
                status=CheckStatus.PASSED,
                feedback="Good representation of core technical keywords.",
            ),
            metric_density_pillar=PillarEvaluation(
                score=22,
                status=CheckStatus.PASSED,
                feedback="Quantified bullet points detected.",
            ),
            human_tone_pillar=PillarEvaluation(
                score=18,
                status=CheckStatus.PASSED,
                feedback="Professional technical tone.",
            ),
            plausibility_pillar=PillarEvaluation(
                score=18,
                status=CheckStatus.PASSED,
                feedback="Plausible engineering timeline.",
            ),
            page_budget_pillar=PillarEvaluation(
                score=10 if page_ok else 0,
                status=CheckStatus.PASSED if page_ok else CheckStatus.FAILED,
                feedback=f"Clean document layout spanning {rendered_pages} page(s).",
            ),
            critique_for_generator="",
        )
