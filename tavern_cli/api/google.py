"""
Google (Gemini) API provider with OpenAI-compatible endpoint.

Google AI now provides an OpenAI-compatible API endpoint:
https://generativelanguage.googleapis.com/v1beta/openai/

This allows using standard OpenAI message format and streaming protocol.

Classes:
    GoogleProvider: Google Gemini API client using OpenAI-compatible endpoint
"""

import json
from typing import AsyncIterator, Optional
import httpx

from tavern_cli.api.base import APIProvider, APIError, AuthError


class GoogleProvider(APIProvider):
    """
    Google (Gemini) API client using OpenAI-compatible endpoint.

    Google AI now provides an OpenAI-compatible API that uses standard
    OpenAI message formats and streaming protocol. This simplifies
    integration and ensures compatibility.

    Attributes:
        api_key: Google API key
        model: Model identifier (e.g., "gemini-2.0-flash-exp", "gemini-1.5-pro")
        endpoint: API endpoint URL (OpenAI-compatible)
        temperature: Sampling temperature (0.0-2.0)
        max_tokens: Maximum tokens to generate

    Example:
        >>> provider = GoogleProvider(
        ...     api_key="AIza...",
        ...     model="gemini-2.0-flash-exp"
        ... )
        >>> messages = [{"role": "user", "content": "Hello!"}]
        >>> async for chunk in provider.stream_chat(messages):
        ...     print(chunk, end="", flush=True)
    """

    def __init__(
        self,
        model: str = "gemini-2.0-flash-exp",
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None,
        temperature: float = 0.9,
        max_tokens: int = 500,
        top_p: float = 1.0
    ):
        """
        Initialize Google provider with OpenAI-compatible endpoint.

        Args:
            model: Model identifier
                  Options: gemini-2.0-flash-exp, gemini-1.5-pro, gemini-1.5-flash
            api_key: Google API key
            endpoint: API endpoint URL (default: OpenAI-compatible endpoint)
            temperature: Sampling temperature (0.0-2.0)
            max_tokens: Maximum tokens to generate
            top_p: Nucleus sampling parameter (0.0-1.0)
        """
        # Use OpenAI-compatible endpoint
        default_endpoint = "https://generativelanguage.googleapis.com/v1beta/openai"

        super().__init__(
            model,
            api_key,
            endpoint or default_endpoint
        )
        self.endpoint = self.endpoint.rstrip('/')
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.top_p = top_p

    @property
    def name(self) -> str:
        """Get the provider name."""
        return "Google"

    def count_tokens(self, text: str) -> int:
        """
        Count tokens for Gemini models.

        Note: Google doesn't provide a public tokenizer for Gemini.
        This uses a rough approximation (4 chars ≈ 1 token).

        Args:
            text: Text to count tokens for

        Returns:
            Approximate token count
        """
        # Rough approximation: 1 token ≈ 4 characters
        return len(text) // 4

    def validate_config(self) -> tuple[bool, Optional[str]]:
        """Validate Google configuration."""
        if not self.api_key:
            return False, "Google API key required"
        return super().validate_config()

    async def stream_chat(
        self,
        messages: list[dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> AsyncIterator[str]:
        """
        Stream a chat completion from Gemini using OpenAI-compatible endpoint.

        Uses httpx to communicate with Google's OpenAI-compatible API endpoint,
        which accepts standard OpenAI message format and returns SSE streams.

        Args:
            messages: List of message dicts with 'role' and 'content' keys
                     Roles: 'system', 'user', 'assistant'
            temperature: Override default temperature (optional)
            max_tokens: Override default max_tokens (optional)

        Yields:
            String chunks of the assistant's response

        Raises:
            APIError: If API request fails
            AuthError: If authentication fails
        """
        # Use provided parameters or fall back to instance defaults
        temp = temperature if temperature is not None else self.temperature
        max_tok = max_tokens if max_tokens is not None else self.max_tokens

        # Prepare request payload (OpenAI-compatible format)
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temp,
            "max_tokens": max_tok,
            "top_p": self.top_p,
            "stream": True
        }

        # Construct URL for OpenAI-compatible endpoint
        url = f"{self.endpoint}/chat/completions"

        # Prepare headers with API key
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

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
                    if response.status_code == 401 or response.status_code == 403:
                        raise AuthError("Invalid Google API key")
                    elif response.status_code != 200:
                        error_text = await response.aread()
                        raise APIError(
                            f"API request failed with status {response.status_code}: "
                            f"{error_text.decode('utf-8', errors='ignore')}"
                        )

                    # Process streaming response (Server-Sent Events format)
                    async for line in response.aiter_lines():
                        # Skip empty lines
                        if not line.strip():
                            continue

                        # Lines start with "data: "
                        if not line.startswith("data: "):
                            continue

                        # Remove "data: " prefix
                        data_str = line[6:]

                        # Check for stream end marker
                        if data_str == "[DONE]":
                            break

                        try:
                            # Parse JSON chunk (OpenAI format)
                            chunk = json.loads(data_str)

                            # Extract content from delta
                            if "choices" in chunk and len(chunk["choices"]) > 0:
                                choice = chunk["choices"][0]
                                delta = choice.get("delta", {})
                                content = delta.get("content")

                                if content:
                                    yield content

                            # Check for errors in response
                            if "error" in chunk:
                                error = chunk["error"]
                                error_msg = error.get("message", "Unknown error")
                                raise APIError(f"Google API error: {error_msg}")

                        except json.JSONDecodeError:
                            # Skip malformed JSON chunks
                            continue

        except httpx.TimeoutException:
            raise APIError(
                "Request timed out after 60 seconds. "
                "Please check your internet connection and try again."
            )
        except httpx.NetworkError as e:
            raise APIError(
                f"Network error: {e}. Please check your internet connection."
            )
        except httpx.HTTPError as e:
            raise APIError(f"HTTP error: {e}")
        except AuthError:
            # Re-raise auth errors
            raise
        except Exception as e:
            # Catch any unexpected errors
            raise APIError(f"Unexpected error during API request: {e}")

    def get_supported_models(self) -> list[str]:
        """
        Get list of supported Gemini models via OpenAI-compatible endpoint.

        Returns:
            List of model identifiers
        """
        return [
            "gemini-2.0-flash-exp",
            "gemini-2.0-flash-thinking-exp-01-21",
            "gemini-exp-1206",
            "gemini-1.5-pro",
            "gemini-1.5-flash",
            "gemini-1.5-flash-8b"
        ]
