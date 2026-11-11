"""Gemini LLM Provider implementation."""

from typing import Dict, List, Optional
import google.generativeai as genai
from src.config import settings
from src.providers.base import ILLMProvider
from src.providers.rate_limiter import ProviderRateLimiter


class GeminiProvider(ILLMProvider):
    """Google Gemini Provider using official client."""

    def __init__(
        self,
        api_key: str,
        default_model: Optional[str] = None,
        rate_limiter: Optional[ProviderRateLimiter] = None,
    ):
        super().__init__(rate_limiter=rate_limiter)
        self.api_key = api_key
        self.default_model = default_model
        if self.api_key and "dummy" not in self.api_key.lower():
            genai.configure(api_key=self.api_key)

    @property
    def provider_name(self) -> str:
        return "GEMINI"

    async def _generate_impl(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        if not self.api_key or "dummy" in self.api_key.lower():
            raise ValueError("Gemini API key is not configured or dummy.")

        model_name = model or self.default_model or settings.GEMINI_MODEL or "gemini-2.0-flash"
        client_model = genai.GenerativeModel(
            model_name=model_name,
            system_instruction=system_prompt if system_prompt else None,
            generation_config={"temperature": temperature, "max_output_tokens": max_tokens},
        )

        prompt_parts = [m.get("content", "") for m in messages]
        full_prompt = "\n\n".join(prompt_parts)

        response = await client_model.generate_content_async(full_prompt)
        return response.text
