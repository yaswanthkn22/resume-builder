"""Stage 1: Career Strategist & Content Writer Agent."""

from typing import Optional
from src.config import settings
from src.models.profile import BaseProfile
from src.models.options import TailorOptions
from src.prompts.manager import PromptManager
from src.providers.base import ILLMProvider
from src.providers.factory import LLMProviderFactory


class CareerStrategistAgent:
    """Dissects target JD and semantically projects candidate capabilities."""

    def __init__(self, provider: Optional[ILLMProvider] = None):
        self._provider = provider

    def _get_provider(self, options: Optional[TailorOptions] = None) -> ILLMProvider:
        if self._provider:
            return self._provider
        provider_name = (options.strategist_provider if options else None) or settings.DEFAULT_STRATEGIST_PROVIDER
        return LLMProviderFactory.get_provider(provider_name)

    async def generate_strategy(
        self,
        job_description: Optional[str] = None,
        base_profile: Optional[BaseProfile] = None,
        resume_text: Optional[str] = None,
        options: Optional[TailorOptions] = None,
        *args,
        **kwargs,
    ) -> str:
        """
        Synthesizes structured strategic resume content matching JD.
        Accepts either structured BaseProfile or raw extracted resume text (from PDF).
        Provides comprehensive, sufficient content for experienced senior profiles.
        """
        # Positional flexibility: handle generate_strategy(sample_profile, jd)
        if isinstance(job_description, BaseProfile):
            actual_profile = job_description
            actual_jd = base_profile if isinstance(base_profile, str) else (args[0] if args else "")
            base_profile = actual_profile
            job_description = actual_jd

        provider = self._get_provider(options)

        # Format candidate representation
        if base_profile:
            profile_repr = base_profile.model_dump_json(indent=2, by_alias=True)
        elif resume_text:
            profile_repr = f"Base Resume Document Content:\n{resume_text}"
        else:
            raise ValueError("Either base_profile or resume_text must be provided.")

        system_prompt = PromptManager.get_system_prompt("strategist")

        user_prompt = f"""Target Job Description:
\"\"\"
{job_description or ''}
\"\"\"

Candidate Fluid Profile / Document:
\"\"\"
{profile_repr}
\"\"\"

Synthesize a comprehensive, authoritative tailored resume in JSON format.
Ensure sufficient technical depth, Google X-Y-Z metrics, and architectural accomplishments representing the candidate's full experience.
"""

        messages = [{"role": "user", "content": user_prompt}]
        response_text = await provider.generate(
            messages=messages,
            system_prompt=system_prompt,
            model=settings.STRATEGIST_MODEL,
            temperature=0.4,
        )

        return response_text
