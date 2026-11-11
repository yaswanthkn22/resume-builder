"""Stage 2: Document Architect & Typographic Designer Agent."""

import re
from typing import Optional
from jinja2 import Template
from src.config import settings
from src.models.options import StyleIntent, TailorOptions
from src.prompts.manager import PromptManager
from src.providers.base import ILLMProvider
from src.providers.factory import LLMProviderFactory


class DocumentArchitectAgent:
    """Synthesizes complete, valid Typst markup matching candidate story & target layout."""

    def __init__(self, provider: Optional[ILLMProvider] = None):
        self._provider = provider

    def _get_provider(self, options: Optional[TailorOptions] = None) -> ILLMProvider:
        if self._provider:
            return self._provider
        provider_name = (options.architect_provider if options else None) or settings.DEFAULT_ARCHITECT_PROVIDER
        return LLMProviderFactory.get_provider(provider_name)

    def _clean_typst_output(self, raw_code: str) -> str:
        """Strips markdown code blocks if the LLM wrapped the Typst markup."""
        code = raw_code.strip()
        pattern = r"^```(?:typst)?\s*\n(.*?)\n```$"
        match = re.search(pattern, code, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return code

    async def generate_typst_markup(
        self,
        strategic_content: str,
        target_pages: Optional[int] = None,
        style_intent: Optional[StyleIntent] = None,
        critique: Optional[str] = None,
        previous_compiler_error: Optional[str] = None,
        options: Optional[TailorOptions] = None,
        *args,
        **kwargs,
    ) -> str:
        """
        Synthesizes complete Typst source code (.typ).
        Incorporate compiler errors and critic feedback for self-healing retries.
        """
        provider = self._get_provider(options)

        raw_system_prompt = PromptManager.get_system_prompt("architect")
        system_prompt = Template(raw_system_prompt).render()

        user_prompt_parts = [
            "Synthesize complete, valid Typst markup (.typ) for this experienced candidate resume.",
            f"Strategic Resume Content:\n\"\"\"\n{strategic_content}\n\"\"\"",
        ]

        if previous_compiler_error or critique:
            user_prompt_parts.append("\n⚠️ RETRY INSTRUCTIONS (Self-Healing Required):")
            if previous_compiler_error:
                user_prompt_parts.append(f"- Typst Compiler Diagnostic Error:\n  {previous_compiler_error}")
            if critique:
                user_prompt_parts.append(f"- Quality Critic Audit Feedback:\n  {critique}")
            user_prompt_parts.append("Fix all formatting/syntax errors and ensure clean, elegant Typst compilation.")

        messages = [{"role": "user", "content": "\n".join(user_prompt_parts)}]

        raw_response = await provider.generate(
            messages=messages,
            system_prompt=system_prompt,
            model=settings.ARCHITECT_MODEL,
            temperature=0.2,
        )

        return self._clean_typst_output(raw_response)
