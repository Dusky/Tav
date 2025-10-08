"""
OpenAI API provider with streaming support.

This module provides an interface to OpenAI's chat completion API with
streaming responses. Handles API errors gracefully and yields response
chunks as they arrive.

Classes:
    OpenAIProvider: OpenAI API client with streaming chat support
"""

import json
from typing import AsyncIterator, Optional
import httpx

from tavern_cli.api.base import APIProvider, APIError, AuthError
from tavern_cli.utils.tokenizers import count_tokens

# Backward compatibility alias
OpenAIError = APIError


class OpenAIProvider(APIProvider):
    """
    OpenAI API client with streaming chat completion support.

    This class handles communication with OpenAI's API, including:
    - Streaming chat completions
    - Error handling and retries
    - Proper request formatting

    Attributes:
        api_key: OpenAI API key
        model: Model identifier (e.g., "gpt-4-turbo-preview")
        endpoint: API endpoint URL
        temperature: Sampling temperature (0.0-2.0)
        max_tokens: Maximum tokens to generate
        top_p: Nucleus sampling parameter
        frequency_penalty: Frequency penalty
        presence_penalty: Presence penalty

    Example:
        >>> provider = OpenAIProvider(
        ...     api_key="sk-...",
        ...     model="gpt-4-turbo-preview"
        ... )
        >>> messages = [{"role": "user", "content": "Hello!"}]
        >>> async for chunk in provider.stream_chat(messages):
        ...     print(chunk, end="", flush=True)
    """

    def __init__(
        self,
        model: str = "gpt-4-turbo-preview",
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None,
        temperature: float = 0.9,
        max_tokens: int = 500,
        top_p: float = 1.0,
        frequency_penalty: float = 0.0,
        presence_penalty: float = 0.0
    ):
        """
        Initialize OpenAI provider.

        Args:
            model: Model identifier
            api_key: OpenAI API key
            endpoint: API endpoint URL (default: https://api.openai.com/v1)
            temperature: Sampling temperature (0.0-2.0)
            max_tokens: Maximum tokens to generate
            top_p: Nucleus sampling parameter (0.0-1.0)
            frequency_penalty: Frequency penalty (-2.0 to 2.0)
            presence_penalty: Presence penalty (-2.0 to 2.0)
        """
        super().__init__(model, api_key, endpoint or "https://api.openai.com/v1")
        self.endpoint = self.endpoint.rstrip('/')
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.top_p = top_p
        self.frequency_penalty = frequency_penalty
        self.presence_penalty = presence_penalty

    @property
    def name(self) -> str:
        """Get the provider name."""
        return "OpenAI"

    def count_tokens(self, text: str) -> int:
        """Count tokens using OpenAI's tokenizer."""
        return count_tokens(text, self.model)

    def validate_config(self) -> tuple[bool, Optional[str]]:
        """Validate OpenAI configuration."""
        if not self.api_key:
            return False, "OpenAI API key required"
        if not self.api_key.startswith(("sk-", "sess-")):
            return False, "Invalid OpenAI API key format"
        return super().validate_config()

    async def stream_chat(
        self,
        messages: list[dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> AsyncIterator[str]:
        """
        Stream a chat completion from OpenAI.

        Sends messages to OpenAI's chat completion API and yields response
        chunks as they arrive. This allows displaying partial responses
        to the user in real-time.

        Args:
            messages: List of message dicts with 'role' and 'content' keys
                     Roles: 'system', 'user', 'assistant'
            temperature: Override default temperature (optional)
            max_tokens: Override default max_tokens (optional)

        Yields:
            String chunks of the assistant's response

        Raises:
            OpenAIError: If API request fails

        Example:
            >>> messages = [
            ...     {"role": "system", "content": "You are a helpful assistant."},
            ...     {"role": "user", "content": "Hello!"}
            ... ]
            >>> async for chunk in provider.stream_chat(messages):
            ...     print(chunk, end="", flush=True)
            'Hello! How can I help you today?'
        """
        # Use provided parameters or fall back to instance defaults
        temp = temperature if temperature is not None else self.temperature
        max_tok = max_tokens if max_tokens is not None else self.max_tokens

        # Prepare request payload
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temp,
            "max_tokens": max_tok,
            "top_p": self.top_p,
            "frequency_penalty": self.frequency_penalty,
            "presence_penalty": self.presence_penalty,
            "stream": True  # Enable streaming
        }

        # Prepare headers
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        # Construct full URL
        url = f"{self.endpoint}/chat/completions"

        try:
            # Create HTTP client with timeout
            async with httpx.AsyncClient(timeout=60.0) as client:
                # Make streaming POST request
                async with client.stream(
                    "POST",
                    url,
                    json=payload,
                    headers=headers
                ) as response:
                    # Check for HTTP errors
                    if response.status_code != 200:
                        error_text = await response.aread()
                        raise OpenAIError(
                            f"API request failed with status {response.status_code}: "
                            f"{error_text.decode('utf-8', errors='ignore')}"
                        )

                    # Process streaming response line by line
                    async for line in response.aiter_lines():
                        # Skip empty lines
                        if not line.strip():
                            continue

                        # Lines start with "data: "
                        if not line.startswith("data: "):
                            continue

                        # Remove "data: " prefix
                        data_str = line[6:]

                        # Check for end of stream
                        if data_str == "[DONE]":
                            break

                        try:
                            # Parse JSON chunk
                            chunk = json.loads(data_str)

                            # Extract content delta
                            if "choices" in chunk and len(chunk["choices"]) > 0:
                                delta = chunk["choices"][0].get("delta", {})
                                content = delta.get("content", "")

                                # Yield non-empty content
                                if content:
                                    yield content

                        except json.JSONDecodeError:
                            # Skip malformed JSON chunks
                            continue

        except httpx.TimeoutException:
            raise OpenAIError(
                "Request timed out after 60 seconds. "
                "Please check your internet connection and try again."
            )
        except httpx.NetworkError as e:
            raise OpenAIError(
                f"Network error: {e}. Please check your internet connection."
            )
        except httpx.HTTPError as e:
            raise OpenAIError(
                f"HTTP error: {e}"
            )
        except Exception as e:
            # Catch any unexpected errors
            raise OpenAIError(
                f"Unexpected error during API request: {e}"
            )

    async def complete_chat(
        self,
        messages: list[dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        Get a complete (non-streaming) chat response.

        Convenience method that collects all chunks from stream_chat
        and returns the complete response as a single string.

        Args:
            messages: List of message dicts with 'role' and 'content' keys
            temperature: Override default temperature (optional)
            max_tokens: Override default max_tokens (optional)

        Returns:
            Complete response text

        Raises:
            OpenAIError: If API request fails

        Example:
            >>> messages = [{"role": "user", "content": "Say hello"}]
            >>> response = await provider.complete_chat(messages)
            >>> print(response)
            'Hello! How can I help you today?'
        """
        # Collect all chunks
        chunks = []
        async for chunk in self.stream_chat(messages, temperature, max_tokens):
            chunks.append(chunk)

        # Join into single string
        return "".join(chunks)

    def validate_api_key(self) -> bool:
        """
        Check if the API key is set and non-empty.

        Returns:
            True if API key appears valid, False otherwise

        Example:
            >>> provider.validate_api_key()
            True
        """
        return bool(self.api_key and len(self.api_key) > 0)
