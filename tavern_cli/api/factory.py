"""
Provider factory for creating API provider instances.

This module provides a factory function to create the appropriate
API provider based on settings configuration.

Functions:
    create_provider: Factory function to create API providers
"""

from typing import Optional

from tavern_cli.api.base import APIProvider
from tavern_cli.api.openai import OpenAIProvider
from tavern_cli.api.anthropic import AnthropicProvider
from tavern_cli.api.google import GoogleProvider
from tavern_cli.api.deepseek import DeepSeekProvider
from tavern_cli.api.compatible import CompatibleProvider
from tavern_cli.storage.config import APISettings, GenerationSettings


def create_provider(
    api_settings: APISettings,
    generation_settings: GenerationSettings
) -> APIProvider:
    """
    Factory function to create appropriate provider from settings.

    This function examines the provider type in settings and creates
    the corresponding provider instance with the correct API key,
    model, and generation parameters.

    Args:
        api_settings: API settings with provider and keys
        generation_settings: Generation parameters

    Returns:
        Configured APIProvider instance

    Raises:
        ValueError: If provider unknown or config invalid

    Example:
        >>> from tavern_cli.storage.config import load_settings
        >>> settings = load_settings()
        >>> provider = create_provider(settings.api, settings.generation)
        >>> provider.name
        'OpenAI'
    """
    provider_name = api_settings.provider.lower()

    # Get API key for the current provider
    api_key = api_settings.get_api_key()

    # Common generation parameters
    common_params = {
        "model": api_settings.model,
        "api_key": api_key,
        "temperature": generation_settings.temperature,
        "max_tokens": generation_settings.max_tokens,
        "top_p": generation_settings.top_p
    }

    # Create provider based on type
    if provider_name == "openai":
        return OpenAIProvider(
            **common_params,
            endpoint=api_settings.endpoint,
            frequency_penalty=generation_settings.frequency_penalty,
            presence_penalty=generation_settings.presence_penalty
        )

    elif provider_name == "anthropic":
        return AnthropicProvider(**common_params)

    elif provider_name == "google":
        return GoogleProvider(**common_params)

    elif provider_name == "deepseek":
        return DeepSeekProvider(
            **common_params,
            frequency_penalty=generation_settings.frequency_penalty,
            presence_penalty=generation_settings.presence_penalty
        )

    elif provider_name == "compatible":
        # Compatible provider requires endpoint from settings
        endpoint = getattr(api_settings, "compatible_endpoint", None)
        if not endpoint:
            raise ValueError(
                "Compatible provider requires 'compatible_endpoint' in settings"
            )

        # Use compatible_key if available
        compatible_key = getattr(api_settings, "compatible_key", None)

        return CompatibleProvider(
            model=api_settings.model,
            endpoint=endpoint,
            api_key=compatible_key,
            temperature=generation_settings.temperature,
            max_tokens=generation_settings.max_tokens,
            top_p=generation_settings.top_p,
            frequency_penalty=generation_settings.frequency_penalty,
            presence_penalty=generation_settings.presence_penalty
        )

    else:
        raise ValueError(
            f"Unknown provider '{provider_name}'. "
            f"Valid options: openai, anthropic, google, deepseek, compatible"
        )


def get_available_providers() -> list[str]:
    """
    Get list of available provider names.

    Returns:
        List of provider identifiers

    Example:
        >>> get_available_providers()
        ['openai', 'anthropic', 'google', 'deepseek', 'compatible']
    """
    return ["openai", "anthropic", "google", "deepseek", "compatible"]


def validate_provider_config(
    api_settings: APISettings
) -> tuple[bool, Optional[str]]:
    """
    Validate provider configuration without creating the provider.

    Args:
        api_settings: API settings to validate

    Returns:
        Tuple of (is_valid, error_message)
        - is_valid: True if config is valid
        - error_message: None if valid, error string if invalid

    Example:
        >>> from tavern_cli.storage.config import APISettings
        >>> settings = APISettings(provider="openai", openai_key="sk-test")
        >>> is_valid, error = validate_provider_config(settings)
        >>> is_valid
        True
    """
    provider_name = api_settings.provider.lower()

    # Check if provider is known
    if provider_name not in get_available_providers():
        return False, f"Unknown provider '{provider_name}'"

    # Get API key
    api_key = api_settings.get_api_key()

    # Validate provider-specific requirements
    if provider_name == "openai":
        if not api_key:
            return False, "OpenAI API key required"
        if not api_key.startswith(("sk-", "sess-")):
            return False, "Invalid OpenAI API key format"

    elif provider_name == "anthropic":
        if not api_key:
            return False, "Anthropic API key required"
        if not api_key.startswith("sk-ant-"):
            return False, "Invalid Anthropic API key format"

    elif provider_name == "google":
        if not api_key:
            return False, "Google API key required"

    elif provider_name == "deepseek":
        if not api_key:
            return False, "DeepSeek API key required"

    elif provider_name == "compatible":
        endpoint = getattr(api_settings, "compatible_endpoint", None)
        if not endpoint:
            return False, "Compatible endpoint required"
        if not endpoint.startswith(("http://", "https://")):
            return False, "Endpoint must start with http:// or https://"

    return True, None
