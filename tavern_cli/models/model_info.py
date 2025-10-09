"""
Model information data structures.

This module defines data models for AI model metadata fetched from
provider APIs. Used for dynamic model selection and display.

Classes:
    ModelInfo: Information about an available AI model
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class ModelInfo:
    """
    Information about an available AI model.

    Attributes:
        id: Unique model identifier (e.g., "gpt-4-turbo")
        name: Human-readable display name
        context_length: Maximum context window in tokens
        owned_by: Organization/provider owning the model
        supports_vision: Whether the model supports image inputs
        supports_function_calling: Whether the model supports function/tool calling
        description: Optional description of model capabilities

    Example:
        >>> model = ModelInfo(
        ...     id="gpt-4-turbo-preview",
        ...     name="GPT-4 Turbo",
        ...     context_length=128000,
        ...     owned_by="openai"
        ... )
        >>> print(f"{model.name} ({model.context_length:,} tokens)")
        GPT-4 Turbo (128,000 tokens)
    """

    id: str
    name: str
    context_length: int
    owned_by: str = ""
    supports_vision: bool = False
    supports_function_calling: bool = False
    description: Optional[str] = None

    def __str__(self) -> str:
        """
        Format model info for display.

        Returns:
            Formatted string with name and context length
        """
        return f"{self.name} ({self.context_length:,} tokens)"

    @property
    def short_name(self) -> str:
        """
        Get shortened model name for compact display.

        Returns:
            Model ID with common prefixes removed
        """
        # Remove common prefixes for cleaner display
        prefixes = ["models/", "google/", "openai/", "anthropic/"]
        short = self.id
        for prefix in prefixes:
            if short.startswith(prefix):
                short = short[len(prefix):]
        return short
