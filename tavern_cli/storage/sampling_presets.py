"""
Sampling parameter presets.

This module provides factory functions for creating preset generation
and context settings optimized for different use cases.

Functions:
    get_preset: Get a preset by name
    list_presets: List available preset names
    create_creative_preset: High temperature for creative responses
    create_balanced_preset: Balanced settings for general use
    create_precise_preset: Lower temperature for focused responses
    create_deterministic_preset: Very low temperature for consistency
"""

from typing import Tuple, Optional
from tavern_cli.storage.config import GenerationSettings, ContextSettings


# Built-in presets as tuples of (GenerationSettings, ContextSettings)
PRESETS = {}


def create_creative_preset() -> Tuple[GenerationSettings, ContextSettings]:
    """
    Create settings for creative, varied responses.

    High temperature and nucleus sampling for maximum variety.
    Good for creative writing and roleplay.

    Returns:
        Tuple of (GenerationSettings, ContextSettings)
    """
    gen = GenerationSettings(
        temperature=1.1,
        max_tokens=600,
        top_p=0.9,
        frequency_penalty=0.3,
        presence_penalty=0.3
    )
    ctx = ContextSettings()  # Use defaults
    return (gen, ctx)


def create_balanced_preset() -> Tuple[GenerationSettings, ContextSettings]:
    """
    Create balanced settings for general use.

    Moderate temperature with standard sampling. Good default
    for most conversations.

    Returns:
        Tuple of (GenerationSettings, ContextSettings)
    """
    gen = GenerationSettings(
        temperature=0.9,
        max_tokens=500,
        top_p=1.0,
        frequency_penalty=0.0,
        presence_penalty=0.0
    )
    ctx = ContextSettings()  # Use defaults
    return (gen, ctx)


def create_precise_preset() -> Tuple[GenerationSettings, ContextSettings]:
    """
    Create settings for focused, coherent responses.

    Lower temperature for more predictable outputs. Good for
    task-oriented or serious conversations.

    Returns:
        Tuple of (GenerationSettings, ContextSettings)
    """
    gen = GenerationSettings(
        temperature=0.7,
        max_tokens=500,
        top_p=0.95,
        frequency_penalty=0.1,
        presence_penalty=0.1
    )
    ctx = ContextSettings()  # Use defaults
    return (gen, ctx)


def create_deterministic_preset() -> Tuple[GenerationSettings, ContextSettings]:
    """
    Create settings for consistent, deterministic responses.

    Very low temperature for maximum consistency. Good for
    testing or when you need repeatable outputs.

    Returns:
        Tuple of (GenerationSettings, ContextSettings)
    """
    gen = GenerationSettings(
        temperature=0.1,
        max_tokens=400,
        top_p=0.5,
        frequency_penalty=0.0,
        presence_penalty=0.0
    )
    ctx = ContextSettings()  # Use defaults
    return (gen, ctx)


# Register presets
PRESETS = {
    "creative": create_creative_preset,
    "balanced": create_balanced_preset,
    "precise": create_precise_preset,
    "deterministic": create_deterministic_preset,
}


def get_preset(name: str) -> Optional[Tuple[GenerationSettings, ContextSettings]]:
    """
    Get a preset by name.

    Args:
        name: Preset name (case-insensitive)

    Returns:
        Tuple of (GenerationSettings, ContextSettings), or None if not found

    Example:
        >>> gen, ctx = get_preset("creative")
        >>> gen.temperature
        1.1
    """
    name = name.lower()
    if name in PRESETS:
        return PRESETS[name]()
    return None


def list_presets() -> list[str]:
    """
    List available preset names.

    Returns:
        List of preset names

    Example:
        >>> list_presets()
        ['creative', 'balanced', 'precise', 'deterministic']
    """
    return list(PRESETS.keys())
