"""Application configuration settings using Pydantic Settings."""

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PORT: int = 8001
    HOST: str = "0.0.0.0"
    ENVIRONMENT: str = "development"
    INTERNAL_API_KEY: str = "sample_secret_key_123"

    # LLM Provider API Keys
    DEEPSEEK_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""

    # Default LLM Providers for each pipeline stage
    DEFAULT_STRATEGIST_PROVIDER: str = "MOCK"
    DEFAULT_ARCHITECT_PROVIDER: str = "MOCK"
    DEFAULT_CRITIC_PROVIDER: str = "MOCK"

    # Model Names per Provider (configured via environment variables)
    DEEPSEEK_MODEL: str = "deepseek-reasoner"
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"
    OPENAI_MODEL: str = "gpt-4o"
    GOOGLE_CLOUD_PROJECT: str = ""
    GOOGLE_CLOUD_LOCATION: str = "global"
    GOOGLE_SERVICE_ACCOUNT_JSON: str = ""
    GEMINI_MODEL: str = "gemini-3.8-flash"
    GEMINI_THINKING_LEVEL: Literal["MINIMAL", "LOW", "MEDIUM", "HIGH"] | None = None

    # Max Output Tokens per Provider (configured via environment variables)
    DEEPSEEK_MAX_TOKENS: int = 8192
    ANTHROPIC_MAX_TOKENS: int = 4096
    OPENAI_MAX_TOKENS: int = 4096
    GEMINI_MAX_TOKENS: int = 8192

    # Provider Rate Limits (RPM and Concurrency Ceilings)
    DEEPSEEK_MAX_RPM: int = 30
    DEEPSEEK_MAX_CONCURRENCY: int = 4
    ANTHROPIC_MAX_RPM: int = 50
    ANTHROPIC_MAX_CONCURRENCY: int = 5
    OPENAI_MAX_RPM: int = 100
    OPENAI_MAX_CONCURRENCY: int = 8
    GEMINI_MAX_RPM: int = 60
    GEMINI_MAX_CONCURRENCY: int = 6

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
