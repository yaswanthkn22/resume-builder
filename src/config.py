"""Application configuration settings using Pydantic Settings."""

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

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
