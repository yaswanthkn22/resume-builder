"""LLM Provider Factory to instantiate and resolve providers dynamically."""

from typing import Dict, List, Optional
from src.config import settings
from src.providers.base import ILLMProvider
from src.providers.mock_provider import MockLLMProvider
from src.providers.deepseek import DeepSeekProvider
from src.providers.anthropic_provider import AnthropicProvider
from src.providers.openai_provider import OpenAIProvider
from src.providers.gemini_provider import GeminiProvider
from src.providers.rate_limiter import ProviderRateLimiter


class LLMProviderFactory:
    """Factory resolving LLM providers dynamically with env-configured model names and rate limiters."""

    _instances: Dict[str, ILLMProvider] = {}

    @classmethod
    def get_provider(cls, provider_name: Optional[str] = None) -> ILLMProvider:
        """
        Resolves provider by name. If not specified or unknown, falls back to MOCK.
        """
        name = (provider_name or "MOCK").upper().strip()

        if name not in cls._instances:
            if name == "DEEPSEEK":
                limiter = ProviderRateLimiter(
                    max_rpm=settings.DEEPSEEK_MAX_RPM,
                    max_concurrency=settings.DEEPSEEK_MAX_CONCURRENCY,
                )
                cls._instances[name] = DeepSeekProvider(
                    api_key=settings.DEEPSEEK_API_KEY,
                    default_model=settings.DEEPSEEK_MODEL,
                    rate_limiter=limiter,
                )
            elif name == "ANTHROPIC":
                limiter = ProviderRateLimiter(
                    max_rpm=settings.ANTHROPIC_MAX_RPM,
                    max_concurrency=settings.ANTHROPIC_MAX_CONCURRENCY,
                )
                cls._instances[name] = AnthropicProvider(
                    api_key=settings.ANTHROPIC_API_KEY,
                    default_model=settings.ANTHROPIC_MODEL,
                    rate_limiter=limiter,
                )
            elif name == "OPENAI":
                limiter = ProviderRateLimiter(
                    max_rpm=settings.OPENAI_MAX_RPM,
                    max_concurrency=settings.OPENAI_MAX_CONCURRENCY,
                )
                cls._instances[name] = OpenAIProvider(
                    api_key=settings.OPENAI_API_KEY,
                    default_model=settings.OPENAI_MODEL,
                    rate_limiter=limiter,
                )
            elif name == "GEMINI":
                limiter = ProviderRateLimiter(
                    max_rpm=settings.GEMINI_MAX_RPM,
                    max_concurrency=settings.GEMINI_MAX_CONCURRENCY,
                )
                cls._instances[name] = GeminiProvider(
                    api_key=settings.GEMINI_API_KEY,
                    default_model=settings.GEMINI_MODEL,
                    rate_limiter=limiter,
                )
            else:
                # Default to MockLLMProvider with fast, non-blocking limiter
                limiter = ProviderRateLimiter(max_rpm=100000, max_concurrency=1000)
                cls._instances[name] = MockLLMProvider(rate_limiter=limiter)

        return cls._instances[name]

    @classmethod
    def set_mock_instance(cls, mock_provider: MockLLMProvider) -> None:
        """Injects custom mock instance (e.g. for testing specific error paths)."""
        cls._instances["MOCK"] = mock_provider

    @classmethod
    def reset_instances(cls) -> None:
        """Clears cached instances."""
        cls._instances.clear()

    @classmethod
    def get_available_providers(cls) -> List[str]:
        return ["DEEPSEEK", "ANTHROPIC", "OPENAI", "GEMINI", "MOCK"]

    @classmethod
    def get_roles_models(cls) -> Dict[str, List[str]]:
        return {
            "strategist": ["deepseek-reasoner", "claude-3-7-sonnet", "gpt-4o", settings.GEMINI_MODEL],
            "architect": ["claude-3-5-sonnet", "deepseek-chat", "gpt-4o", settings.GEMINI_MODEL],
            "critic": ["deepseek-chat", "claude-3-5-haiku", "gpt-4o-mini", settings.GEMINI_MODEL],
        }

    @classmethod
    def _get_provider_model(cls, provider_name: str) -> str:
        name = provider_name.upper().strip()
        if name == "DEEPSEEK":
            return settings.DEEPSEEK_MODEL
        elif name == "ANTHROPIC":
            return settings.ANTHROPIC_MODEL
        elif name == "OPENAI":
            return settings.OPENAI_MODEL
        elif name == "GEMINI":
            return settings.GEMINI_MODEL
        return "mock-model"

    @classmethod
    def get_default_configuration(cls) -> Dict[str, str]:
        strat_prov = settings.DEFAULT_STRATEGIST_PROVIDER
        arch_prov = settings.DEFAULT_ARCHITECT_PROVIDER
        crit_prov = settings.DEFAULT_CRITIC_PROVIDER

        return {
            "strategist": f"{strat_prov} ({cls._get_provider_model(strat_prov)})",
            "architect": f"{arch_prov} ({cls._get_provider_model(arch_prov)})",
            "critic": f"{crit_prov} ({cls._get_provider_model(crit_prov)})",
        }
