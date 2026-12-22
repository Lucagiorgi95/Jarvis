"""Prompt versionati di Jarvis (persona, riassunto…)."""

from jarvis.brain.prompts.capabilities import describe_capabilities, web_limits
from jarvis.brain.prompts.loader import Prompt, load_prompt

__all__ = ["Prompt", "describe_capabilities", "load_prompt", "web_limits"]
