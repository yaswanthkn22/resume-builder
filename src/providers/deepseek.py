"""DeepSeek LLM Provider implementation."""

from typing import Dict, List, Optional
import httpx
from src.config import settings
from src.providers.base import ILLMProvider
from src.providers.rate_limiter import ProviderRateLimiter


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
        max_tokens: int = 4096,
    ) -> str:
        if not self.api_key or "dummy" in self.api_key.lower():
            raise ValueError("DeepSeek API key is not configured or dummy.")

        model_name = model or self.default_model or settings.DEEPSEEK_MODEL or "deepseek-reasoner"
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
            "max_tokens": max_tokens,
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
