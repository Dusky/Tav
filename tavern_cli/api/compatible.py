"""
OpenAI-compatible API provider.

This provider works with any OpenAI-compatible endpoint, including:
- Ollama (http://localhost:11434/v1)
- LM Studio (http://localhost:1234/v1)
- vLLM (http://localhost:8000/v1)
- Text Generation WebUI
- And other compatible services

Classes:
    CompatibleProvider: OpenAI-compatible API client with streaming support
"""

from typing import Optional

from tavern_cli.api.openai import OpenAIProvider


class CompatibleProvider(OpenAIProvider):
    """
    OpenAI-compatible API client with streaming chat completion support.

    This provider works with any service that implements the OpenAI API format.
    Common use cases include local and remote inference servers.

    Attributes:
        api_key: API key (optional for local servers)
        model: Model identifier
        endpoint: Custom API endpoint URL
        temperature: Sampling temperature (0.0-2.0)
        max_tokens: Maximum tokens to generate
        top_p: Nucleus sampling parameter
        frequency_penalty: Frequency penalty
        presence_penalty: Presence penalty

    Example:
        >>> # Using a local server
        >>> provider = CompatibleProvider(
        ...     model="your-model-name",
        ...     endpoint="http://localhost:8000/v1",
        ...     api_key=None  # Most local servers don't require auth
        ... )
        >>> messages = [{"role": "user", "content": "Hello!"}]
        >>> async for chunk in provider.stream_chat(messages):
        ...     print(chunk, end="", flush=True)

        >>> # Using a remote compatible endpoint
        >>> provider = CompatibleProvider(
        ...     model="remote-model",
        ...     endpoint="https://api.example.com/v1",
        ...     api_key="your-api-key"
        ... )
    """

    def __init__(
        self,
        model: str,
        endpoint: str,
        api_key: Optional[str] = None,
        temperature: float = 0.9,
        max_tokens: int = 500,
        top_p: float = 1.0,
        frequency_penalty: float = 0.0,
        presence_penalty: float = 0.0
    ):
        """
        Initialize OpenAI-compatible provider.

        Args:
            model: Model identifier (depends on the service)
            endpoint: API endpoint URL
                     Examples:
                     - Local vLLM: "http://localhost:8000/v1"
                     - Local LM Studio: "http://localhost:1234/v1"
                     - Local Ollama: "http://localhost:11434/v1"
                     - Remote service: "https://api.example.com/v1"
            api_key: API key (optional, many local servers don't require it)
            temperature: Sampling temperature (0.0-2.0)
            max_tokens: Maximum tokens to generate
            top_p: Nucleus sampling parameter (0.0-1.0)
            frequency_penalty: Frequency penalty (-2.0 to 2.0)
            presence_penalty: Presence penalty (-2.0 to 2.0)
        """
        # Use "none" as default API key for local servers that don't validate
        api_key_value = api_key or "none"

        super().__init__(
            model=model,
            api_key=api_key_value,
            endpoint=endpoint,
            temperature=temperature,
            max_tokens=max_tokens,
            top_p=top_p,
            frequency_penalty=frequency_penalty,
            presence_penalty=presence_penalty
        )

        # Store original endpoint for display
        self._display_endpoint = endpoint

    @property
    def name(self) -> str:
        """Get the provider name with endpoint info."""
        # Extract host from endpoint for cleaner display
        try:
            from urllib.parse import urlparse
            parsed = urlparse(self._display_endpoint)
            host = parsed.netloc or parsed.path
            return f"Compatible ({host})"
        except Exception:
            return f"Compatible ({self._display_endpoint})"

    def validate_config(self) -> tuple[bool, Optional[str]]:
        """Validate compatible provider configuration."""
        if not self.endpoint:
            return False, "Endpoint URL required for compatible provider"

        # Basic URL validation
        if not self.endpoint.startswith(("http://", "https://")):
            return False, "Endpoint must start with http:// or https://"

        # Model is required
        if not self.model:
            return False, "Model name required"

        return True, None

    def get_supported_models(self) -> list[str]:
        """
        Get list of supported models.

        Note: Compatible providers can support any models. This returns
        a placeholder list. Query the actual endpoint for available models.

        Returns:
            List with current model
        """
        return [self.model]
