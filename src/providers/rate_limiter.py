"""Reusable Rate Limiter and Resilience Engine for LLM Providers."""

import asyncio
import logging
import random
import time
from typing import Optional

logger = logging.getLogger(__name__)


def is_rate_limit_error(exc: Exception) -> bool:
    """Detects HTTP 429, Quota Exhaustion, or Rate Limit errors across all LLM SDKs."""
    # Check explicit HTTP status codes
    status_code = getattr(exc, "status_code", None) or getattr(exc, "status", None)
    if status_code == 429:
        return True

    # Check response attribute if present (e.g. httpx.HTTPStatusError, OpenAI/Anthropic APIStatusError)
    response = getattr(exc, "response", None)
    if response is not None:
        resp_status = getattr(response, "status_code", None)
        if resp_status == 429:
            return True

    exc_type = type(exc).__name__.lower()
    exc_str = str(exc).lower()

    if any(k in exc_type for k in ("ratelimit", "resourceexhausted", "quotaexceeded")):
        return True

    rate_limit_keywords = (
        "429",
        "rate limit",
        "ratelimit",
        "too many requests",
        "quota exceeded",
        "resource exhausted",
        "tokens per minute",
        "requests per minute",
    )
    return any(k in exc_str for k in rate_limit_keywords)


def extract_retry_after(exc: Exception) -> Optional[float]:
    """Attempts to extract recommended retry-after delay from exception headers or attributes."""
    retry_after = getattr(exc, "retry_after", None)
    if retry_after is not None:
        try:
            return float(retry_after)
        except (ValueError, TypeError):
            pass

    response = getattr(exc, "response", None)
    if response is not None:
        headers = getattr(response, "headers", {})
        if headers:
            header_val = headers.get("retry-after") or headers.get("Retry-After")
            if header_val:
                try:
                    return float(header_val)
                except (ValueError, TypeError):
                    pass

    return None


class ProviderRateLimiter:
    """
    Asynchronous Token Bucket Rate Limiter with Concurrency Gating.
    
    - Controls Requests Per Minute (RPM) via a token refill bucket.
    - Limits concurrent in-flight requests via an asyncio.Semaphore.
    """

    def __init__(self, max_rpm: int = 60, max_concurrency: int = 5):
        self.max_rpm = max(1, max_rpm)
        self.max_concurrency = max(1, max_concurrency)
        self.tokens = float(self.max_rpm)
        self.refill_rate = self.max_rpm / 60.0  # tokens per second
        self.last_refill = time.monotonic()
        self.semaphore = asyncio.Semaphore(self.max_concurrency)
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Acquires a concurrency slot and waits for an available token."""
        await self.semaphore.acquire()
        try:
            async with self._lock:
                while True:
                    now = time.monotonic()
                    elapsed = now - self.last_refill
                    self.last_refill = now
                    # Refill tokens based on elapsed wall time
                    self.tokens = min(float(self.max_rpm), self.tokens + elapsed * self.refill_rate)

                    if self.tokens >= 1.0:
                        self.tokens -= 1.0
                        break

                    # Wait until next token is available
                    wait_time = (1.0 - self.tokens) / self.refill_rate
                    await asyncio.sleep(min(wait_time, 2.0))
        except Exception:
            self.semaphore.release()
            raise

    def release(self) -> None:
        """Releases the concurrency slot."""
        self.semaphore.release()
