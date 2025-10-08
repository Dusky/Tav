"""
Token counting utilities using tiktoken.

This module provides functions for counting tokens in text using OpenAI's
tiktoken library. Token counting is essential for managing context windows
and staying within API limits.

Supports provider-specific token counting:
- OpenAI: Uses tiktoken
- Anthropic (Claude): Estimates ~4 chars per token
- Google (Gemini): Estimates ~4 chars per token
- DeepSeek: Uses tiktoken (OpenAI-compatible)
- Compatible: Estimates ~4 chars per token

Functions:
    count_tokens: Count tokens in a text string
    count_messages_tokens: Count tokens in a list of messages
    get_tokenizer: Get a cached tokenizer for a model
    estimate_tokens: Estimate tokens when tiktoken unavailable
    get_provider_from_model: Detect provider from model name
"""

from typing import Optional
import tiktoken


# Cache for tokenizer instances to avoid repeated initialization
_tokenizer_cache: dict[str, tiktoken.Encoding] = {}


def get_provider_from_model(model: str) -> str:
    """
    Detect the provider from a model name.

    Args:
        model: Model identifier

    Returns:
        Provider name: "openai", "anthropic", "google", "deepseek", or "compatible"

    Example:
        >>> get_provider_from_model("gpt-4")
        'openai'
        >>> get_provider_from_model("claude-3-sonnet-20240229")
        'anthropic'
    """
    model_lower = model.lower()

    if "gpt" in model_lower or model_lower.startswith("o1"):
        return "openai"
    elif "claude" in model_lower:
        return "anthropic"
    elif "gemini" in model_lower:
        return "google"
    elif "deepseek" in model_lower:
        return "deepseek"
    else:
        return "compatible"


def estimate_tokens(text: str) -> int:
    """
    Estimate token count when tiktoken is not available.

    Uses a simple heuristic: ~4 characters per token, which is
    reasonably accurate for English text across most models.

    Args:
        text: Text to estimate tokens for

    Returns:
        Estimated token count

    Example:
        >>> estimate_tokens("Hello world")
        3
    """
    if not text:
        return 0

    # Average ~4 characters per token for most models
    return max(1, len(text) // 4)


def get_tokenizer(model: str = "gpt-4") -> tiktoken.Encoding:
    """
    Get a tokenizer for the specified model.

    Tokenizers are cached to avoid repeated initialization overhead.
    If the exact model isn't found, falls back to cl100k_base encoding
    which works for most modern OpenAI models.

    Args:
        model: Model identifier (e.g., "gpt-4-turbo-preview", "gpt-3.5-turbo")

    Returns:
        tiktoken.Encoding instance for the model

    Example:
        >>> tokenizer = get_tokenizer("gpt-4")
        >>> tokens = tokenizer.encode("Hello world")
        >>> len(tokens)
        2
    """
    # Check cache first
    if model in _tokenizer_cache:
        return _tokenizer_cache[model]

    try:
        # Try to get encoding for the specific model
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        # Fall back to cl100k_base (used by gpt-4, gpt-3.5-turbo)
        encoding = tiktoken.get_encoding("cl100k_base")

    # Cache the tokenizer
    _tokenizer_cache[model] = encoding

    return encoding


def count_tokens(text: str, model: str = "gpt-4") -> int:
    """
    Count the number of tokens in a text string.

    Uses tiktoken for OpenAI/DeepSeek models, estimates for others.
    This handles all providers gracefully.

    Args:
        text: Text to count tokens for
        model: Model to use for tokenization (default: "gpt-4")

    Returns:
        Number of tokens in the text

    Example:
        >>> count_tokens("Hello, world!", "gpt-4")
        4
        >>> count_tokens("Hello, world!", "claude-3-sonnet")
        3  # Estimated
    """
    if not text:
        return 0

    # Detect provider
    provider = get_provider_from_model(model)

    # Use tiktoken for OpenAI and DeepSeek (OpenAI-compatible)
    if provider in ("openai", "deepseek"):
        try:
            tokenizer = get_tokenizer(model)
            tokens = tokenizer.encode(text)
            return len(tokens)
        except Exception:
            # Fall back to estimation if tiktoken fails
            return estimate_tokens(text)

    # For other providers, use estimation
    # Anthropic, Google, and compatible endpoints don't have public tokenizers
    return estimate_tokens(text)


def count_messages_tokens(
    messages: list[dict[str, str]],
    model: str = "gpt-4"
) -> int:
    """
    Count tokens in a list of messages (OpenAI format).

    This function accurately counts tokens for a message list as it would
    be sent to the OpenAI API, including the overhead tokens for message
    formatting (role markers, separators, etc.).

    The token counting follows OpenAI's formula:
    - Each message has overhead: role tokens + message wrapper tokens
    - GPT-4 and GPT-3.5-turbo use specific per-message overhead

    Args:
        messages: List of message dicts with 'role' and 'content' keys
        model: Model identifier (default: "gpt-4")

    Returns:
        Total token count for the message list

    Example:
        >>> messages = [
        ...     {"role": "system", "content": "You are helpful."},
        ...     {"role": "user", "content": "Hello!"}
        ... ]
        >>> count_messages_tokens(messages)
        20  # Approximate, includes message overhead
    """
    # Get tokenizer
    tokenizer = get_tokenizer(model)

    # Determine per-message overhead based on model
    # These values are based on OpenAI's token counting guide
    if "gpt-4" in model or "gpt-3.5-turbo" in model:
        tokens_per_message = 3  # <|start|>role<|end|>content
        tokens_per_name = 1  # If a name is present
    else:
        # Conservative estimate for unknown models
        tokens_per_message = 4
        tokens_per_name = 1

    total_tokens = 0

    # Count tokens in each message
    for message in messages:
        # Add per-message overhead
        total_tokens += tokens_per_message

        # Count tokens in each field
        for key, value in message.items():
            # Convert value to string if needed
            text = str(value) if not isinstance(value, str) else value

            # Count tokens in the value
            total_tokens += len(tokenizer.encode(text))

            # Add extra tokens if this is the 'name' field
            if key == "name":
                total_tokens += tokens_per_name

    # Add final overhead for response priming
    total_tokens += 3  # <|start|>assistant

    return total_tokens


def estimate_token_limit(model: str) -> int:
    """
    Estimate the context window size for a model.

    Returns the approximate maximum token limit for various models
    across all providers. Used for context management and warnings.

    Args:
        model: Model identifier

    Returns:
        Estimated token limit for the model

    Example:
        >>> estimate_token_limit("gpt-4")
        8192
        >>> estimate_token_limit("claude-3-opus-20240229")
        200000
    """
    model_lower = model.lower()

    # OpenAI models
    openai_limits = {
        "gpt-4-turbo-preview": 128000,
        "gpt-4-turbo": 128000,
        "gpt-4-1106-preview": 128000,
        "gpt-4-0125-preview": 128000,
        "gpt-4": 8192,
        "gpt-4-0613": 8192,
        "gpt-4-32k": 32768,
        "gpt-3.5-turbo": 16385,
        "gpt-3.5-turbo-16k": 16385,
        "gpt-3.5-turbo-1106": 16385,
        "o1-preview": 128000,
        "o1-mini": 128000,
    }

    # Anthropic models
    anthropic_limits = {
        "claude-3-opus": 200000,
        "claude-3-sonnet": 200000,
        "claude-3-haiku": 200000,
        "claude-2.1": 200000,
        "claude-2.0": 100000,
    }

    # Google models
    google_limits = {
        "gemini-1.5-pro": 2000000,  # 2M context!
        "gemini-1.5-flash": 1000000,
        "gemini-pro": 32000,
        "gemini-pro-vision": 16000,
    }

    # DeepSeek models
    deepseek_limits = {
        "deepseek-chat": 64000,
        "deepseek-coder": 16000,
    }

    # Combine all limits
    all_limits = {
        **openai_limits,
        **anthropic_limits,
        **google_limits,
        **deepseek_limits
    }

    # Check for exact match
    if model in all_limits:
        return all_limits[model]

    # Check for partial matches
    for model_prefix, limit in all_limits.items():
        if model_lower.startswith(model_prefix.lower()):
            return limit

    # Default to conservative estimate for unknown models
    return 4096


def trim_messages_to_limit(
    messages: list[dict[str, str]],
    token_limit: int,
    model: str = "gpt-4",
    preserve_system: bool = True
) -> list[dict[str, str]]:
    """
    Trim message list to fit within token limit.

    Removes oldest messages (excluding system prompts if preserve_system=True)
    until the token count is under the limit. This ensures we don't exceed
    the model's context window.

    Args:
        messages: List of message dicts
        token_limit: Maximum tokens allowed
        model: Model identifier for accurate token counting
        preserve_system: If True, never remove system messages (default: True)

    Returns:
        Trimmed list of messages that fits within token limit

    Example:
        >>> messages = [system_msg, user1, assistant1, user2, assistant2]
        >>> trimmed = trim_messages_to_limit(messages, token_limit=100)
        >>> len(trimmed) < len(messages)
        True
    """
    # If already under limit, return as-is
    current_tokens = count_messages_tokens(messages, model)
    if current_tokens <= token_limit:
        return messages

    # Separate system messages from conversation
    system_messages = []
    conversation_messages = []

    for message in messages:
        if preserve_system and message.get("role") == "system":
            system_messages.append(message)
        else:
            conversation_messages.append(message)

    # Start with system messages
    result_messages = system_messages.copy()

    # Add conversation messages from the end (most recent first)
    # Keep adding until we hit the limit
    for message in reversed(conversation_messages):
        # Try adding this message
        test_messages = result_messages + [message]
        test_tokens = count_messages_tokens(test_messages, model)

        if test_tokens <= token_limit:
            # Add to the beginning of result (after system messages)
            result_messages.append(message)
        else:
            # Hit the limit, stop adding
            break

    # Reverse the conversation part to restore chronological order
    # System messages stay at the beginning
    if preserve_system and system_messages:
        conversation_part = result_messages[len(system_messages):]
        conversation_part.reverse()
        result_messages = system_messages + conversation_part
    else:
        result_messages.reverse()

    return result_messages
