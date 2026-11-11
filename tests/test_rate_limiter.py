"""Tests for Rate Limiter and Multi-Provider Resilience Engine."""

import asyncio
import time
import pytest
from src.providers.base import ILLMProvider
from src.providers.rate_limiter import (
    ProviderRateLimiter,
    extract_retry_after,
    is_rate_limit_error,
)


class MockRateLimitedProvider(ILLMProvider):
    """Test provider with controllable failure behaviors."""

    def __init__(self, failure_count: int = 0, error_type: str = "429", rate_limiter=None):
        super().__init__(rate_limiter=rate_limiter or ProviderRateLimiter(max_rpm=100000, max_concurrency=100))
        self.failure_count = failure_count
        self.error_type = error_type
        self.attempts = 0

    @property
    def provider_name(self) -> str:
        return "TEST_PROVIDER"

    async def _generate_impl(
        self,
        messages,
        system_prompt=None,
        model=None,
        temperature=0.7,
        max_tokens=4096,
    ) -> str:
        self.attempts += 1
        if self.attempts <= self.failure_count:
            if self.error_type == "429":
                err = Exception("Rate limit reached. HTTP 429: Too Many Requests.")
                setattr(err, "status_code", 429)
                raise err
            elif self.error_type == "value_error":
                raise ValueError("Invalid credentials or payload.")
            elif self.error_type == "retry_after":
                err = Exception("HTTP 429: retry after header attached")
                setattr(err, "status_code", 429)
                setattr(err, "retry_after", 0.05)
                raise err
            else:
                raise RuntimeError("Generic server fault")
        return "SUCCESS_RESPONSE"


def test_is_rate_limit_error_detection():
    # 1. Status code 429
    e1 = Exception("Some message")
    setattr(e1, "status_code", 429)
    assert is_rate_limit_error(e1) is True

    # 2. String containing 429 / rate limit
    e2 = RuntimeError("Error from server: Rate limit exceeded (429)")
    assert is_rate_limit_error(e2) is True

    e3 = Exception("ResourceExhausted: Quota exceeded for model")
    assert is_rate_limit_error(e3) is True

    # 3. Non-rate-limit errors
    e4 = ValueError("API key dummy or missing")
    assert is_rate_limit_error(e4) is False

    e5 = KeyError("missing_field")
    assert is_rate_limit_error(e5) is False


def test_extract_retry_after():
    e1 = Exception("Rate limit")
    setattr(e1, "retry_after", 1.5)
    assert extract_retry_after(e1) == 1.5

    class MockResp:
        headers = {"retry-after": "2.2"}

    e2 = Exception("Rate limit")
    setattr(e2, "response", MockResp())
    assert extract_retry_after(e2) == 2.2

    e3 = Exception("Plain error")
    assert extract_retry_after(e3) is None


@pytest.mark.asyncio
async def test_rate_limiter_concurrency_and_tokens():
    limiter = ProviderRateLimiter(max_rpm=6000, max_concurrency=2)
    
    # Acquire 2 slots
    await limiter.acquire()
    await limiter.acquire()
    assert limiter.semaphore.locked() is True

    # Releasing unlocks semaphore
    limiter.release()
    assert limiter.semaphore.locked() is False
    limiter.release()


@pytest.mark.asyncio
async def test_provider_recovers_after_rate_limit():
    provider = MockRateLimitedProvider(failure_count=2, error_type="429")
    
    # Should fail twice with 429, backoff, and succeed on 3rd attempt
    result = await provider.generate(
        messages=[{"role": "user", "content": "hi"}],
        max_retries=3,
    )
    assert result == "SUCCESS_RESPONSE"
    assert provider.attempts == 3


@pytest.mark.asyncio
async def test_provider_fails_when_max_retries_exceeded():
    provider = MockRateLimitedProvider(failure_count=5, error_type="429")
    
    # max_retries = 2 means 1 initial attempt + 2 retries = 3 total attempts
    with pytest.raises(Exception, match="429"):
        await provider.generate(
            messages=[{"role": "user", "content": "hi"}],
            max_retries=2,
        )
    assert provider.attempts == 3


@pytest.mark.asyncio
async def test_provider_non_rate_limit_error_aborts_immediately():
    provider = MockRateLimitedProvider(failure_count=3, error_type="value_error")
    
    # Non-429 error must NOT retry
    with pytest.raises(ValueError, match="Invalid credentials"):
        await provider.generate(
            messages=[{"role": "user", "content": "hi"}],
            max_retries=3,
        )
    assert provider.attempts == 1


@pytest.mark.asyncio
async def test_provider_respects_retry_after():
    provider = MockRateLimitedProvider(failure_count=1, error_type="retry_after")
    
    t0 = time.monotonic()
    result = await provider.generate(
        messages=[{"role": "user", "content": "hi"}],
        max_retries=2,
    )
    t1 = time.monotonic()

    assert result == "SUCCESS_RESPONSE"
    assert provider.attempts == 2
    # Should have waited at least ~0.05s retry_after
    assert (t1 - t0) >= 0.04
