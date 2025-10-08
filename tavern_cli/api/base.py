"""
Base API provider interface.

This module defines the abstract base class that all API providers must implement.
It provides a consistent interface for streaming chat completions regardless of
the underlying API (OpenAI, Anthropic, Google, etc.).

Classes:
    APIProvider: Abstract base class for all providers

Exceptions:
    APIError: Base exception for API operations
    AuthError: Authentication/API key errors
    RateLimitError: Rate limit exceeded
    InvalidResponseError: Malformed API response
"""

from abc import ABC, abstractmethod
from typing import AsyncIterator, Optional


class APIError(Exception):
    """
    Base exception for API provider errors.

    Used for general API failures, network issues, etc.
    """
    pass


class AuthError(APIError):
    """
    Exception raised for authentication/authorization failures.

    Raised when API key is missing, invalid, or unauthorized.
    """
    pass


class RateLimitError(APIError):
    """
    Exception raised when API rate limit is exceeded.

    Includes information about retry timing if available.
    """
    pass


class InvalidResponseError(APIError):
    """
    Exception raised when API response is malformed or unexpected.

    Raised when response doesn't match expected format or schema.
    """
    pass


class APIProvider(ABC):
    """
    Abstract base class for AI API providers.

    All providers (OpenAI, Anthropic, Google, etc.) must implement this interface
    to ensure consistent behavior across the application. Providers handle:
    - Streaming chat completions
    - Message format conversion
    - Error handling
    - Token counting

    Attributes:
        name: Provider name (e.g., "OpenAI", "Anthropic")
        model: Model identifier (e.g., "gpt-4", "claude-3-sonnet")
        api_key: API key for authentication (may be optional for local)
        endpoint: API endpoint URL

    Example:
        >>> provider = OpenAIProvider(api_key="sk-...", model="gpt-4")
        >>> async for chunk in provider.stream_chat(messages):
        ...     print(chunk, end="")
    """

    def __init__(
        self,
        model: str,
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None,
        **kwargs
    ):
        """
        Initialize the API provider.

        Args:
            model: Model identifier
            api_key: API key for authentication (optional for local models)
            endpoint: Custom API endpoint URL (optional)
            **kwargs: Provider-specific parameters (temperature, max_tokens, etc.)
        """
        self.model = model
        self.api_key = api_key
        self.endpoint = endpoint
        self.provider_params = kwargs

    @property
    @abstractmethod
    def name(self) -> str:
        """
        Get the provider name.

        Returns:
            Human-readable provider name (e.g., "OpenAI", "Anthropic")
        """
        pass

    @abstractmethod
    async def stream_chat(
        self,
        messages: list[dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> AsyncIterator[str]:
        """
        Stream chat completion responses.

        Takes a list of messages in OpenAI format and streams the response
        text chunks as they arrive from the API.

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature override (optional)
            max_tokens: Maximum tokens override (optional)

        Yields:
            String chunks of the response text

        Raises:
            AuthError: Invalid or missing API key
            RateLimitError: Rate limit exceeded
            InvalidResponseError: Malformed response
            APIError: Other API failures

        Example:
            >>> messages = [
            ...     {"role": "system", "content": "You are helpful."},
            ...     {"role": "user", "content": "Hello!"}
            ... ]
            >>> async for chunk in provider.stream_chat(messages):
            ...     print(chunk, end="", flush=True)
        """
        pass

    @abstractmethod
    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text for this provider's model.

        Different providers may use different tokenizers, so token counts
        can vary between providers even for the same text.

        Args:
            text: Text to count tokens for

        Returns:
            Approximate token count

        Example:
            >>> count = provider.count_tokens("Hello, world!")
            >>> print(count)
            4
        """
        pass

    def get_supported_models(self) -> list[str]:
        """
        Get list of models supported by this provider.

        Returns:
            List of model identifiers this provider can use

        Example:
            >>> models = provider.get_supported_models()
            >>> print(models)
            ['gpt-4', 'gpt-4-turbo', 'gpt-3.5-turbo']
        """
        return [self.model]

    def validate_config(self) -> tuple[bool, Optional[str]]:
        """
        Validate provider configuration.

        Checks if required settings (API key, endpoint, etc.) are present
        and valid.

        Returns:
            Tuple of (is_valid, error_message)
            If valid, error_message is None

        Example:
            >>> valid, error = provider.validate_config()
            >>> if not valid:
            ...     print(f"Config error: {error}")
        """
        # Default implementation - providers can override
        if not self.model:
            return False, "Model not specified"

        return True, None

    def format_messages(
        self,
        messages: list[dict[str, str]]
    ) -> list[dict[str, str]]:
        """
        Convert messages to provider-specific format.

        Some providers (like Anthropic) require different message formats
        than the OpenAI standard. This method handles conversion.

        Default implementation returns messages unchanged. Providers that
        need conversion should override this.

        Args:
            messages: Messages in OpenAI format

        Returns:
            Messages in provider's format

        Example:
            >>> formatted = provider.format_messages(openai_messages)
        """
        return messages

    def __repr__(self) -> str:
        """
        String representation of the provider.

        Returns:
            String showing provider name and model
        """
        return f"{self.name}(model={self.model})"
