"""Prompt manager for dynamic prompt configuration with strict schema validation."""

import json
from pathlib import Path
from typing import Optional

from src.models.api import PromptStageConfig, PromptsConfig

PROMPTS_FILE_PATH = Path(__file__).resolve().parents[2] / "prompts.json"


class PromptManager:
    """Loads and caches structured prompts from prompts.json with auto-reload on modification."""

    _prompts: Optional[PromptsConfig] = None
    _last_mtime: float = 0.0

    @classmethod
    def _load(cls) -> None:
        if not PROMPTS_FILE_PATH.exists():
            return
        mtime = PROMPTS_FILE_PATH.stat().st_mtime
        if mtime > cls._last_mtime or cls._prompts is None:
            try:
                with open(PROMPTS_FILE_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                cls._prompts = PromptsConfig.model_validate(data)
                cls._last_mtime = mtime
            except Exception as e:
                print(f"Error loading and validating prompts.json: {e}")

    @classmethod
    def get_all(cls) -> PromptsConfig:
        cls._load()
        if cls._prompts is None:
            # Fallback default empty configuration if missing
            return PromptsConfig(
                strategist=PromptStageConfig(system_prompt=""),
                architect=PromptStageConfig(system_prompt=""),
                critic=PromptStageConfig(system_prompt=""),
            )
        return cls._prompts

    @classmethod
    def get_system_prompt(cls, stage: str, fallback: str = "") -> str:
        """Returns the system prompt for a stage ('strategist', 'architect', 'critic')."""
        prompts = cls.get_all()
        stage_cfg = getattr(prompts, stage, None)
        if stage_cfg and stage_cfg.system_prompt:
            return stage_cfg.system_prompt
        return fallback

    @classmethod
    def update_prompts(cls, new_prompts: PromptsConfig) -> PromptsConfig:
        """Updates prompts.json with validated PromptsConfig structure."""
        cls._prompts = new_prompts
        with open(PROMPTS_FILE_PATH, "w", encoding="utf-8") as f:
            f.write(new_prompts.model_dump_json(indent=2, exclude_none=True))
        cls._last_mtime = PROMPTS_FILE_PATH.stat().st_mtime
        return cls._prompts
