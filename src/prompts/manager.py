"""Prompt manager for dynamic prompt configuration."""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

PROMPTS_FILE_PATH = Path("prompts.json").resolve()


class PromptManager:
    """Loads and caches prompts from prompts.json with auto-reload on modification."""

    _prompts: Dict[str, Dict[str, Any]] = {}
    _last_mtime: float = 0.0

    @classmethod
    def _load(cls) -> None:
        if not PROMPTS_FILE_PATH.exists():
            return
        mtime = PROMPTS_FILE_PATH.stat().st_mtime
        if mtime > cls._last_mtime or not cls._prompts:
            try:
                with open(PROMPTS_FILE_PATH, "r", encoding="utf-8") as f:
                    cls._prompts = json.load(f)
                cls._last_mtime = mtime
            except Exception as e:
                print(f"Error loading prompts.json: {e}")

    @classmethod
    def get_all(cls) -> Dict[str, Dict[str, Any]]:
        cls._load()
        return cls._prompts

    @classmethod
    def get_system_prompt(cls, stage: str, fallback: str = "") -> str:
        """Returns the system prompt for a stage ('strategist', 'architect', 'critic')."""
        cls._load()
        stage_dict = cls._prompts.get(stage, {})
        return stage_dict.get("system_prompt", fallback)

    @classmethod
    def update_prompts(cls, new_prompts: Dict[str, Dict[str, Any]]) -> None:
        """Updates prompts.json with new prompt dictionary."""
        cls._prompts = new_prompts
        with open(PROMPTS_FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(new_prompts, f, indent=2)
        cls._last_mtime = PROMPTS_FILE_PATH.stat().st_mtime
