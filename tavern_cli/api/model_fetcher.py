"""
Model fetching from provider APIs.

This module provides functions to fetch available models from each
AI provider's API. Used for dynamic model selection.

Functions:
    fetch_openai_models: Fetch models from OpenAI API
    fetch_anthropic_models: Get Anthropic's model list (hardcoded)
    fetch_gemini_models: Fetch models from Google Gemini API
    fetch_compatible_models: Fetch from OpenAI-compatible endpoints
    fetch_models: Main entry point to fetch models for any provider
"""

import httpx
from typing import List, Optional
from tavern_cli.models.model_info import ModelInfo


class ModelFetchError(Exception):
    """Error fetching models from provider API."""
    pass


async def fetch_openai_models(api_key: str, base_url: str = "https://api.openai.com/v1") -> List[ModelInfo]:
    """
    Fetch available models from OpenAI API.

    Uses the /v1/models endpoint to get a list of available models,
    filtering to chat-capable models only.

    Args:
        api_key: OpenAI API key
        base_url: Base URL for API (default: https://api.openai.com/v1)

    Returns:
        List of ModelInfo objects for chat models

    Raises:
        ModelFetchError: If API request fails

    Example:
        >>> models = await fetch_openai_models("sk-...")
        >>> print([m.name for m in models])
        ['GPT-4 Turbo', 'GPT-3.5 Turbo', ...]
    """
    if not api_key:
        raise ModelFetchError("OpenAI API key is required")

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{base_url}/models",
                headers={"Authorization": f"Bearer {api_key}"}
            )
            response.raise_for_status()
            data = response.json()

        models = []
        for model_data in data.get("data", []):
            model_id = model_data.get("id", "")

            # Filter to chat models (gpt-*, o1-*, etc.)
            if not any(prefix in model_id for prefix in ["gpt-", "o1-", "chatgpt-"]):
                continue

            # Estimate context length based on model ID
            context_length = 8192  # Default
            if "gpt-4" in model_id:
                if "turbo" in model_id or "preview" in model_id:
                    context_length = 128000
                elif "32k" in model_id:
                    context_length = 32768
                else:
                    context_length = 8192
            elif "gpt-3.5" in model_id:
                if "16k" in model_id:
                    context_length = 16384
                else:
                    context_length = 4096
            elif "o1" in model_id:
                context_length = 128000

            models.append(ModelInfo(
                id=model_id,
                name=model_id,  # OpenAI doesn't provide display names
                context_length=context_length,
                owned_by=model_data.get("owned_by", "openai"),
                supports_vision="vision" in model_id or "gpt-4" in model_id,
                supports_function_calling="gpt-4" in model_id or "gpt-3.5" in model_id
            ))

        if not models:
            raise ModelFetchError("No chat models found in OpenAI API response")

        return sorted(models, key=lambda m: (not m.id.startswith("gpt-4"), m.id))

    except httpx.HTTPStatusError as e:
        if e.response.status_code == 401:
            raise ModelFetchError("Invalid OpenAI API key")
        elif e.response.status_code == 429:
            raise ModelFetchError("OpenAI API rate limit exceeded")
        else:
            raise ModelFetchError(f"OpenAI API error: {e.response.status_code}")
    except httpx.RequestError as e:
        raise ModelFetchError(f"Network error fetching OpenAI models: {e}")
    except Exception as e:
        raise ModelFetchError(f"Unexpected error fetching OpenAI models: {e}")


async def fetch_anthropic_models() -> List[ModelInfo]:
    """
    Get available Anthropic Claude models.

    Anthropic doesn't provide a models API endpoint, so we return
    a hardcoded list of known models.

    Returns:
        List of ModelInfo objects for Claude models

    Example:
        >>> models = await fetch_anthropic_models()
        >>> print([m.name for m in models])
        ['Claude Opus 4', 'Claude Sonnet 4.5', ...]
    """
    return [
        ModelInfo(
            id="claude-opus-4-20250514",
            name="Claude Opus 4",
            context_length=200000,
            owned_by="anthropic",
            supports_vision=True,
            supports_function_calling=True,
            description="Most capable Claude model"
        ),
        ModelInfo(
            id="claude-sonnet-4-5-20250929",
            name="Claude Sonnet 4.5",
            context_length=200000,
            owned_by="anthropic",
            supports_vision=True,
            supports_function_calling=True,
            description="Balanced performance and cost"
        ),
        ModelInfo(
            id="claude-sonnet-4-20250514",
            name="Claude Sonnet 4",
            context_length=200000,
            owned_by="anthropic",
            supports_vision=True,
            supports_function_calling=True,
            description="Previous Sonnet version"
        ),
        ModelInfo(
            id="claude-3-5-sonnet-20241022",
            name="Claude 3.5 Sonnet",
            context_length=200000,
            owned_by="anthropic",
            supports_vision=True,
            supports_function_calling=True,
            description="Claude 3.5 family"
        ),
        ModelInfo(
            id="claude-3-opus-20240229",
            name="Claude 3 Opus",
            context_length=200000,
            owned_by="anthropic",
            supports_vision=True,
            supports_function_calling=True,
            description="Most capable Claude 3"
        ),
        ModelInfo(
            id="claude-3-sonnet-20240229",
            name="Claude 3 Sonnet",
            context_length=200000,
            owned_by="anthropic",
            supports_vision=True,
            supports_function_calling=True,
            description="Balanced Claude 3"
        ),
        ModelInfo(
            id="claude-3-haiku-20240307",
            name="Claude 3 Haiku",
            context_length=200000,
            owned_by="anthropic",
            supports_vision=True,
            supports_function_calling=True,
            description="Fastest Claude 3"
        ),
    ]


async def fetch_gemini_models(api_key: str) -> List[ModelInfo]:
    """
    Fetch available models from Google Gemini API.

    Uses the /v1beta/models endpoint to get a list of available models.

    Args:
        api_key: Google API key

    Returns:
        List of ModelInfo objects for Gemini models

    Raises:
        ModelFetchError: If API request fails

    Example:
        >>> models = await fetch_gemini_models("AIza...")
        >>> print([m.name for m in models])
        ['Gemini 1.5 Pro', 'Gemini 1.5 Flash', ...]
    """
    if not api_key:
        raise ModelFetchError("Google API key is required")

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
            )
            response.raise_for_status()
            data = response.json()

        models = []
        for model_data in data.get("models", []):
            # Only include models that support content generation
            supported_actions = model_data.get("supportedGenerationMethods", [])
            if "generateContent" not in supported_actions:
                continue

            model_id = model_data.get("name", "").split("/")[-1]  # Extract ID from "models/gemini-pro"
            display_name = model_data.get("displayName", model_id)

            # Get input token limit (Gemini uses this instead of context_length)
            context_length = model_data.get("inputTokenLimit", 32000)

            models.append(ModelInfo(
                id=model_id,
                name=display_name,
                context_length=context_length,
                owned_by="google",
                supports_vision="vision" in model_id.lower(),
                supports_function_calling=True,  # Most Gemini models support this
                description=model_data.get("description", "")
            ))

        if not models:
            raise ModelFetchError("No generation models found in Gemini API response")

        return sorted(models, key=lambda m: m.name)

    except httpx.HTTPStatusError as e:
        if e.response.status_code == 400:
            raise ModelFetchError("Invalid Google API key")
        elif e.response.status_code == 429:
            raise ModelFetchError("Google API rate limit exceeded")
        else:
            raise ModelFetchError(f"Google API error: {e.response.status_code}")
    except httpx.RequestError as e:
        raise ModelFetchError(f"Network error fetching Gemini models: {e}")
    except Exception as e:
        raise ModelFetchError(f"Unexpected error fetching Gemini models: {e}")


async def fetch_compatible_models(
    endpoint: str,
    api_key: Optional[str] = None
) -> List[ModelInfo]:
    """
    Fetch models from OpenAI-compatible endpoint.

    Used for custom providers that implement the OpenAI /v1/models endpoint.

    Args:
        endpoint: Base URL for the API (e.g., "http://localhost:5000/v1")
        api_key: Optional API key for authentication

    Returns:
        List of ModelInfo objects

    Raises:
        ModelFetchError: If API request fails

    Example:
        >>> models = await fetch_compatible_models("http://localhost:1234/v1")
        >>> print([m.name for m in models])
        ['llama-3-70b', 'mistral-7b', ...]
    """
    if not endpoint:
        raise ModelFetchError("Endpoint URL is required")

    # Ensure endpoint ends with /v1
    if not endpoint.endswith("/v1"):
        endpoint = endpoint.rstrip("/") + "/v1"

    try:
        headers = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{endpoint}/models",
                headers=headers
            )
            response.raise_for_status()
            data = response.json()

        models = []
        for model_data in data.get("data", []):
            model_id = model_data.get("id", "")

            models.append(ModelInfo(
                id=model_id,
                name=model_data.get("name", model_id),
                context_length=model_data.get("context_length", 4096),
                owned_by=model_data.get("owned_by", "custom"),
                supports_vision=model_data.get("supports_vision", False),
                supports_function_calling=model_data.get("supports_function_calling", False)
            ))

        if not models:
            raise ModelFetchError("No models found at compatible endpoint")

        return sorted(models, key=lambda m: m.name)

    except httpx.HTTPStatusError as e:
        raise ModelFetchError(f"Compatible API error: {e.response.status_code}")
    except httpx.RequestError as e:
        raise ModelFetchError(f"Network error fetching compatible models: {e}")
    except Exception as e:
        raise ModelFetchError(f"Unexpected error fetching compatible models: {e}")


async def fetch_models(
    provider: str,
    api_key: Optional[str] = None,
    endpoint: Optional[str] = None
) -> List[ModelInfo]:
    """
    Fetch available models for a given provider.

    Main entry point for fetching models. Delegates to provider-specific
    functions based on the provider name.

    Args:
        provider: Provider name ("openai", "anthropic", "google", "compatible")
        api_key: API key for authentication (required for most providers)
        endpoint: Endpoint URL (required for "compatible" provider)

    Returns:
        List of ModelInfo objects

    Raises:
        ModelFetchError: If fetching fails
        ValueError: If provider is unknown

    Example:
        >>> models = await fetch_models("openai", api_key="sk-...")
        >>> models = await fetch_models("anthropic")
        >>> models = await fetch_models("compatible", endpoint="http://localhost:1234/v1")
    """
    provider = provider.lower()

    if provider == "openai":
        return await fetch_openai_models(api_key or "")
    elif provider == "anthropic":
        return await fetch_anthropic_models()
    elif provider == "google":
        return await fetch_gemini_models(api_key or "")
    elif provider == "compatible":
        return await fetch_compatible_models(endpoint or "", api_key)
    else:
        raise ValueError(f"Unknown provider: {provider}")
