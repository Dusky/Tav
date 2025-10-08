"""
DeepSeek API provider.

DeepSeek uses an OpenAI-compatible API, so this provider simply extends
OpenAIProvider with DeepSeek-specific defaults and endpoint.

Classes:
    DeepSeekProvider: DeepSeek API client with streaming chat support
"""

from typing import Optional

from tavern_cli.api.openai import OpenAIProvider


class DeepSeekProvider(OpenAIProvider):
    """
    DeepSeek API client with streaming chat completion support.

    DeepSeek's API is OpenAI-compatible, so this provider inherits all
    functionality from OpenAIProvider and only overrides the endpoint
    and validation logic.

    Attributes:
        api_key: DeepSeek API key
        model: Model identifier (e.g., "deepseek-chat", "deepseek-coder")
        endpoint: DeepSeek API endpoint
        temperature: Sampling temperature (0.0-2.0)
        max_tokens: Maximum tokens to generate
        top_p: Nucleus sampling parameter
        frequency_penalty: Frequency penalty
        presence_penalty: Presence penalty

    Example:
        >>> provider = DeepSeekProvider(
        ...     api_key="sk-...",
        ...     model="deepseek-chat"
        ... )
        >>> messages = [{"role": "user", "content": "Hello!"}]
        >>> async for chunk in provider.stream_chat(messages):
        ...     print(chunk, end="", flush=True)
    """

    def __init__(
        self,
        model: str = "deepseek-chat",
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None,
        temperature: float = 0.9,
        max_tokens: int = 500,
        top_p: float = 1.0,
        frequency_penalty: float = 0.0,
        presence_penalty: float = 0.0
    ):
        """
        Initialize DeepSeek provider.

        Args:
            model: Model identifier (default: "deepseek-chat")
                  Options: "deepseek-chat", "deepseek-coder"
            api_key: DeepSeek API key
            endpoint: API endpoint URL (default: https://api.deepseek.com/v1)
            temperature: Sampling temperature (0.0-2.0)
            max_tokens: Maximum tokens to generate
            top_p: Nucleus sampling parameter (0.0-1.0)
            frequency_penalty: Frequency penalty (-2.0 to 2.0)
            presence_penalty: Presence penalty (-2.0 to 2.0)
        """
        # Use DeepSeek endpoint if not specified
        deepseek_endpoint = endpoint or "https://api.deepseek.com/v1"

        super().__init__(
            model=model,
            api_key=api_key,
            endpoint=deepseek_endpoint,
            temperature=temperature,
            max_tokens=max_tokens,
            top_p=top_p,
            frequency_penalty=frequency_penalty,
            presence_penalty=presence_penalty
        )

    @property
    def name(self) -> str:
        """Get the provider name."""
        return "DeepSeek"

    def validate_config(self) -> tuple[bool, Optional[str]]:
        """Validate DeepSeek configuration."""
        if not self.api_key:
            return False, "DeepSeek API key required"
        # DeepSeek keys typically start with "sk-" but be flexible
        return True, None

    def get_supported_models(self) -> list[str]:
        """
        Get list of supported DeepSeek models.

        Returns:
            List of model identifiers
        """
        return [
            "deepseek-chat",
            "deepseek-coder"
        ]
