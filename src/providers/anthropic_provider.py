"""Anthropic LLM Provider implementation."""

from typing import Dict, List, Optional
import anthropic
from src.config import settings
from src.providers.base import ILLMProvider
from src.providers.rate_limiter import ProviderRateLimiter


class AnthropicProvider(ILLMProvider):
    """Anthropic Provider using official async client."""

    def __init__(
        self,
        api_key: str,
        default_model: Optional[str] = None,
        rate_limiter: Optional[ProviderRateLimiter] = None,
    ):
        super().__init__(rate_limiter=rate_limiter)
        self.api_key = api_key
        self.default_model = default_model
        self._client: Optional[anthropic.AsyncAnthropic] = None

    @property
    def client(self) -> anthropic.AsyncAnthropic:
        if self._client is None:
            self._client = anthropic.AsyncAnthropic(api_key=self.api_key)
        return self._client

    @property
    def provider_name(self) -> str:
        return "ANTHROPIC"

    async def _generate_impl(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        if not self.api_key or "dummy" in self.api_key.lower():
            raise ValueError("Anthropic API key is not configured or dummy.")

        model_name = model or self.default_model or settings.ANTHROPIC_MODEL or "claude-3-5-sonnet-20241022"

        formatted_messages = [
            {"role": m["role"], "content": m["content"]}
            for m in messages
            if m["role"] in ("user", "assistant")
        ]

        kwargs = {
            "model": model_name,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": formatted_messages,
        }
        if system_prompt:
            kwargs["system"] = system_prompt

        response = await self.client.messages.create(**kwargs)
        return response.content[0].text
