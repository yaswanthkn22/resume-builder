"""Options and styling intent models."""

from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class StyleIntent(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    density: Optional[str] = Field(
        default=None,
        description="compact, normal, or spacious. If None, LLM decides based on profile.",
    )
    visual_tone: Optional[str] = Field(
        default=None,
        description="modern_technical, executive_classic, or startup_minimal. If None, LLM decides.",
        alias="visualTone"
    )
    accent_color: Optional[str] = Field(default=None, alias="accentColor")


class TailorOptions(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    pass_threshold: int = Field(default=85, ge=50, le=100, alias="passThreshold")
    max_retries: int = Field(default=2, ge=0, le=5, alias="maxRetries")
    strategist_provider: Optional[str] = Field(default=None, alias="strategistProvider")
    architect_provider: Optional[str] = Field(default=None, alias="architectProvider")
    critic_provider: Optional[str] = Field(default=None, alias="criticProvider")
