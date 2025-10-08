"""
Anthropic (Claude) API provider with streaming support.

Claude's API differs from OpenAI in several ways:
- System message is a separate parameter, not in messages array
- Messages use content blocks: {"type": "text", "text": "..."}
- Different streaming event format
- Different headers and authentication

Classes:
    AnthropicProvider: Anthropic API client with streaming chat support
"""

import json
from typing import AsyncIterator, Optional
import httpx

from tavern_cli.api.base import APIProvider, APIError, AuthError


class AnthropicProvider(APIProvider):
    """
    Anthropic (Claude) API client with streaming chat completion support.

    This class handles communication with Anthropic's API, including:
    - Converting OpenAI-style messages to Claude format
    - Streaming chat completions
    - Error handling and retries
    - Proper request formatting

    Attributes:
        api_key: Anthropic API key
        model: Model identifier (e.g., "claude-3-opus-20240229")
        endpoint: API endpoint URL
        temperature: Sampling temperature (0.0-1.0)
        max_tokens: Maximum tokens to generate

    Example:
        >>> provider = AnthropicProvider(
        ...     api_key="sk-ant-...",
        ...     model="claude-3-sonnet-20240229"
        ... )
        >>> messages = [{"role": "user", "content": "Hello!"}]
        >>> async for chunk in provider.stream_chat(messages):
        ...     print(chunk, end="", flush=True)
    """

    def __init__(
        self,
        model: str = "claude-3-sonnet-20240229",
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None,
        temperature: float = 0.9,
        max_tokens: int = 500,
        top_p: float = 1.0
    ):
        """
        Initialize Anthropic provider.

        Args:
            model: Model identifier
                  Options: claude-3-opus-20240229, claude-3-sonnet-20240229,
                          claude-3-haiku-20240307, claude-2.1
            api_key: Anthropic API key (starts with sk-ant-)
            endpoint: API endpoint URL (default: https://api.anthropic.com/v1)
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens to generate
            top_p: Nucleus sampling parameter (0.0-1.0)
        """
        super().__init__(
            model,
            api_key,
            endpoint or "https://api.anthropic.com/v1"
        )
        self.endpoint = self.endpoint.rstrip('/')
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.top_p = top_p

    @property
    def name(self) -> str:
        """Get the provider name."""
        return "Anthropic"

    def count_tokens(self, text: str) -> int:
        """
        Count tokens for Claude models.

        Note: Anthropic doesn't provide a public tokenizer.
        This uses a rough approximation (4 chars ≈ 1 token).

        Args:
            text: Text to count tokens for

        Returns:
            Approximate token count
        """
        # Rough approximation: 1 token ≈ 4 characters
        return len(text) // 4

    def validate_config(self) -> tuple[bool, Optional[str]]:
        """Validate Anthropic configuration."""
        if not self.api_key:
            return False, "Anthropic API key required"
        if not self.api_key.startswith("sk-ant-"):
            return False, "Invalid Anthropic API key format (should start with sk-ant-)"
        return super().validate_config()

    def format_messages(
        self,
        messages: list[dict[str, str]]
    ) -> tuple[Optional[str], list[dict]]:
        """
        Convert OpenAI-style messages to Claude format.

        Claude separates system messages from the messages array.
        Also wraps content in content blocks.

        Args:
            messages: OpenAI-style messages with role and content

        Returns:
            Tuple of (system_message, claude_messages)
            - system_message: Optional system prompt text
            - claude_messages: List of messages in Claude format
        """
        system_message = None
        claude_messages = []

        for msg in messages:
            role = msg.get("role", "")
            content = msg.get("content", "")

            if role == "system":
                # Extract system message (Claude only supports one)
                system_message = content
            elif role in ("user", "assistant"):
                # Convert to Claude content block format
                claude_messages.append({
                    "role": role,
                    "content": [
                        {
                            "type": "text",
                            "text": content
                        }
                    ]
                })

        return system_message, claude_messages

    async def stream_chat(
        self,
        messages: list[dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> AsyncIterator[str]:
        """
        Stream a chat completion from Claude.

        Sends messages to Anthropic's messages API and yields response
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

        # Convert messages to Claude format
        system_message, claude_messages = self.format_messages(messages)

        # Prepare request payload
        payload = {
            "model": self.model,
            "messages": claude_messages,
            "temperature": temp,
            "max_tokens": max_tok,
            "top_p": self.top_p,
            "stream": True
        }

        # Add system message if present
        if system_message:
            payload["system"] = system_message

        # Prepare headers
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }

        # Construct full URL
        url = f"{self.endpoint}/messages"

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
                    if response.status_code == 401:
                        raise AuthError("Invalid Anthropic API key")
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

                        # Lines start with "data: " or "event: "
                        if line.startswith("event: "):
                            # Event type line, skip for now
                            continue

                        if not line.startswith("data: "):
                            continue

                        # Remove "data: " prefix
                        data_str = line[6:]

                        try:
                            # Parse JSON chunk
                            chunk = json.loads(data_str)

                            # Handle different event types
                            event_type = chunk.get("type", "")

                            if event_type == "content_block_delta":
                                # Extract text delta
                                delta = chunk.get("delta", {})
                                if delta.get("type") == "text_delta":
                                    text = delta.get("text", "")
                                    if text:
                                        yield text

                            elif event_type == "message_stop":
                                # End of stream
                                break

                            elif event_type == "error":
                                # Error event
                                error = chunk.get("error", {})
                                error_msg = error.get("message", "Unknown error")
                                raise APIError(f"Claude API error: {error_msg}")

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
        Get list of supported Claude models.

        Returns:
            List of model identifiers
        """
        return [
            "claude-3-opus-20240229",
            "claude-3-sonnet-20240229",
            "claude-3-haiku-20240307",
            "claude-2.1",
            "claude-2.0"
        ]
