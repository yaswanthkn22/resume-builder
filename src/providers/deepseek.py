"""DeepSeek LLM Provider implementation."""

import logging
from typing import Dict, List, Optional
import httpx
from src.config import settings
from src.providers.base import ILLMProvider
from src.providers.rate_limiter import ProviderRateLimiter

logger = logging.getLogger("uvicorn.error")


class DeepSeekProvider(ILLMProvider):
    """DeepSeek Provider via OpenAI-compatible REST API."""

    def __init__(
        self,
        api_key: str,
        default_model: Optional[str] = None,
        base_url: str = "https://api.deepseek.com",
        rate_limiter: Optional[ProviderRateLimiter] = None,
    ):
        super().__init__(rate_limiter=rate_limiter)
        self.api_key = api_key
        self.default_model = default_model
        self.base_url = base_url.rstrip("/")

    @property
    def provider_name(self) -> str:
        return "DEEPSEEK"

    async def _generate_impl(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> str:
        if not self.api_key or "dummy" in self.api_key.lower():
            raise ValueError("DeepSeek API key is not configured or dummy.")

        model_name = model or self.default_model or settings.DEEPSEEK_MODEL or "deepseek-reasoner"
        effective_max_tokens = max_tokens if max_tokens is not None else settings.DEEPSEEK_MAX_TOKENS
        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
        formatted_messages.extend(messages)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model_name,
            "messages": formatted_messages,
            "temperature": temperature,
            "max_tokens": effective_max_tokens,
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            choice = data["choices"][0]
            if choice.get("finish_reason") == "length":
                logger.warning(
                    "DeepSeek output was truncated! Reached max_tokens limit of %d. Consider increasing DEEPSEEK_MAX_TOKENS in .env.",
                    effective_max_tokens,
                )
            return choice["message"]["content"]

