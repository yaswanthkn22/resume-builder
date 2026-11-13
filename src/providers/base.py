"""Base LLM Provider Interface with centralized rate limiting and resilience."""

import asyncio
import logging
import random
from time import perf_counter
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from pydantic import BaseModel

from src.providers.rate_limiter import (
    ProviderRateLimiter,
    extract_retry_after,
    is_rate_limit_error,
)

logger = logging.getLogger("uvicorn.error")


class LLMMessage(BaseModel):
    role: str  # "system", "user", "assistant"
    content: str


class ILLMProvider(ABC):
    """
    Abstract Base Class for LLM Providers.
    
    Implements Template Method Pattern:
    - Base `generate()` handles token bucket throttling, concurrency gating,
      and automatic exponential backoff with jitter on HTTP 429/rate-limit errors.
    - Subclasses only implement vendor-specific `_generate_impl()`.
    """

    def __init__(self, rate_limiter: Optional[ProviderRateLimiter] = None):
        self.rate_limiter = rate_limiter or ProviderRateLimiter(max_rpm=60, max_concurrency=5)

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Name of the provider (e.g. MOCK, DEEPSEEK, ANTHROPIC, OPENAI, GEMINI)."""
        pass

    @abstractmethod
    async def _generate_impl(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Vendor-specific generation implementation."""
        pass

    async def generate(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        max_retries: int = 4,
        *,
        stage: str = "generation",
    ) -> str:
        """
        Executes completion with proactive rate-limiting (RPM + concurrency gating)
        and reactive exponential backoff when encountering vendor 429s.
        """
        attempt = 0
        model_name = model or getattr(self, "default_model", None) or "default"
        while True:
            await self.rate_limiter.acquire()
            started = perf_counter()
            logger.info(
                "LLM request stage=%s provider=%s model=%s attempt=%d",
                stage, self.provider_name, model_name, attempt + 1,
            )
            try:
                result = await self._generate_impl(
                    messages=messages,
                    system_prompt=system_prompt,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                logger.info(
                    "LLM success stage=%s provider=%s model=%s elapsed_ms=%d",
                    stage, self.provider_name, model_name, (perf_counter() - started) * 1000,
                )
                return result
            except Exception as e:
                status = getattr(e, "status_code", None) or getattr(getattr(e, "response", None), "status_code", None)
                logger.warning(
                    "LLM failure stage=%s provider=%s model=%s error=%s status=%s elapsed_ms=%d",
                    stage, self.provider_name, model_name, type(e).__name__, status,
                    (perf_counter() - started) * 1000,
                )
                if is_rate_limit_error(e) and attempt < max_retries:
                    attempt += 1
                    retry_after = extract_retry_after(e)
                    if retry_after is not None:
                        backoff = retry_after + random.uniform(0.1, 0.5)
                    else:
                        backoff = min(30.0, (1.5 * (2 ** (attempt - 1))) + random.uniform(0.1, 0.8))

                    logger.warning(
                        f"[{self.provider_name}] Rate limit / 429 encountered (attempt {attempt}/{max_retries}). "
                        f"Retrying in {backoff:.2f}s."
                    )
                    await asyncio.sleep(backoff)
                    continue
                raise
            finally:
                self.rate_limiter.release()
