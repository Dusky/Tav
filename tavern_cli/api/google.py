"""
Google (Gemini) API provider with streaming support.

Gemini's API differs from OpenAI in several ways:
- Uses "contents" instead of "messages"
- Content uses "parts" structure
- API key passed as URL parameter
- System message merged into first user message
- Different streaming format

Classes:
    GoogleProvider: Google Gemini API client with streaming chat support
"""

import json
from typing import AsyncIterator, Optional
import httpx

from tavern_cli.api.base import APIProvider, APIError, AuthError


class GoogleProvider(APIProvider):
    """
    Google (Gemini) API client with streaming chat completion support.

    This class handles communication with Google's Gemini API, including:
    - Converting OpenAI-style messages to Gemini format
    - Streaming chat completions
    - Error handling and retries
    - Proper request formatting

    Attributes:
        api_key: Google API key
        model: Model identifier (e.g., "gemini-pro")
        endpoint: API endpoint URL
        temperature: Sampling temperature (0.0-2.0)
        max_tokens: Maximum tokens to generate

    Example:
        >>> provider = GoogleProvider(
        ...     api_key="AIza...",
        ...     model="gemini-pro"
        ... )
        >>> messages = [{"role": "user", "content": "Hello!"}]
        >>> async for chunk in provider.stream_chat(messages):
        ...     print(chunk, end="", flush=True)
    """

    def __init__(
        self,
        model: str = "gemini-pro",
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None,
        temperature: float = 0.9,
        max_tokens: int = 500,
        top_p: float = 1.0
    ):
        """
        Initialize Google provider.

        Args:
            model: Model identifier
                  Options: gemini-pro, gemini-pro-vision, gemini-1.5-pro
            api_key: Google API key
            endpoint: API endpoint URL (default: https://generativelanguage.googleapis.com/v1beta)
            temperature: Sampling temperature (0.0-2.0)
            max_tokens: Maximum tokens to generate
            top_p: Nucleus sampling parameter (0.0-1.0)
        """
        super().__init__(
            model,
            api_key,
            endpoint or "https://generativelanguage.googleapis.com/v1beta"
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

    def format_messages(
        self,
        messages: list[dict[str, str]]
    ) -> list[dict]:
        """
        Convert OpenAI-style messages to Gemini format.

        Gemini uses a "contents" array with "parts" structure.
        System messages are merged into the first user message.

        Args:
            messages: OpenAI-style messages with role and content

        Returns:
            List of messages in Gemini format
        """
        system_message = None
        gemini_contents = []

        for msg in messages:
            role = msg.get("role", "")
            content = msg.get("content", "")

            if role == "system":
                # Save system message to prepend to first user message
                system_message = content
            elif role == "user":
                # Convert to Gemini format
                text = content
                # Prepend system message to first user message
                if system_message:
                    text = f"{system_message}\n\n{content}"
                    system_message = None  # Only use once

                gemini_contents.append({
                    "role": "user",
                    "parts": [{"text": text}]
                })
            elif role == "assistant":
                # Gemini uses "model" instead of "assistant"
                gemini_contents.append({
                    "role": "model",
                    "parts": [{"text": content}]
                })

        return gemini_contents

    async def stream_chat(
        self,
        messages: list[dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> AsyncIterator[str]:
        """
        Stream a chat completion from Gemini.

        Sends messages to Google's generateContent API and yields response
        chunks as they arrive.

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

        # Convert messages to Gemini format
        gemini_contents = self.format_messages(messages)

        # Prepare request payload
        payload = {
            "contents": gemini_contents,
            "generationConfig": {
                "temperature": temp,
                "maxOutputTokens": max_tok,
                "topP": self.top_p
            }
        }

        # Construct full URL with API key as parameter
        url = f"{self.endpoint}/models/{self.model}:streamGenerateContent"
        params = {"key": self.api_key, "alt": "sse"}

        # Prepare headers
        headers = {
            "Content-Type": "application/json"
        }

        try:
            # Create HTTP client with timeout
            async with httpx.AsyncClient(timeout=60.0) as client:
                # Make streaming POST request
                async with client.stream(
                    "POST",
                    url,
                    params=params,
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

                        try:
                            # Parse JSON chunk
                            chunk = json.loads(data_str)

                            # Extract text from candidates
                            if "candidates" in chunk and len(chunk["candidates"]) > 0:
                                candidate = chunk["candidates"][0]
                                content = candidate.get("content", {})
                                parts = content.get("parts", [])

                                for part in parts:
                                    text = part.get("text", "")
                                    if text:
                                        yield text

                                # Check for finish reason
                                finish_reason = candidate.get("finishReason")
                                if finish_reason and finish_reason != "STOP":
                                    # Handle safety filters or other issues
                                    if finish_reason == "SAFETY":
                                        raise APIError(
                                            "Content filtered by Google safety settings"
                                        )

                            # Check for errors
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
        Get list of supported Gemini models.

        Returns:
            List of model identifiers
        """
        return [
            "gemini-pro",
            "gemini-pro-vision",
            "gemini-1.5-pro",
            "gemini-1.5-flash"
        ]
