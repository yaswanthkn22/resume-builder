"""Application configuration settings using Pydantic Settings."""

from typing import Optional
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

    # Provider Default Model Names (configured via env variables)
    DEEPSEEK_MODEL: str = "deepseek-reasoner"
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"
    OPENAI_MODEL: str = "gpt-4o"
    GEMINI_MODEL: str = "gemini-2.0-flash"

    # Optional Stage-Specific Model Overrides
    STRATEGIST_MODEL: Optional[str] = None
    ARCHITECT_MODEL: Optional[str] = None
    CRITIC_MODEL: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
