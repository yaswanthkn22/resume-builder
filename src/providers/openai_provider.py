"""OpenAI LLM Provider implementation."""

from typing import Dict, List, Optional
import openai
from src.config import settings
from src.providers.base import ILLMProvider
from src.providers.rate_limiter import ProviderRateLimiter


class OpenAIProvider(ILLMProvider):
    """OpenAI Provider using official async client."""

    def __init__(
        self,
        api_key: str,
        default_model: Optional[str] = None,
        rate_limiter: Optional[ProviderRateLimiter] = None,
    ):
        super().__init__(rate_limiter=rate_limiter)
        self.api_key = api_key
        self.default_model = default_model
        self._client: Optional[openai.AsyncOpenAI] = None

    @property
    def client(self) -> openai.AsyncOpenAI:
        if self._client is None:
            self._client = openai.AsyncOpenAI(api_key=self.api_key)
        return self._client

    @property
    def provider_name(self) -> str:
        return "OPENAI"

    async def _generate_impl(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        if not self.api_key or "dummy" in self.api_key.lower():
            raise ValueError("OpenAI API key is not configured or dummy.")

        model_name = model or self.default_model or settings.OPENAI_MODEL or "gpt-4o"
        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
        formatted_messages.extend(messages)

        response = await self.client.chat.completions.create(
            model=model_name,
            messages=formatted_messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or ""
