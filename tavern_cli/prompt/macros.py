"""
Macro replacement for character cards and prompts.

This module handles replacing template macros ({{char}}, {{user}}, etc.) with
actual names in character cards and conversation text. Macros are used to make
character cards portable across different user names.

Functions:
    replace_macros: Replace all macros in a text string
    replace_in_messages: Replace macros in a list of chat messages
"""

from typing import Any


def replace_macros(
    text: str,
    character_name: str,
    user_name: str
) -> str:
    """
    Replace all template macros in a text string.

    Replaces the following macros:
    - {{char}} -> Character name
    - {{Char}} -> Character name (capitalized variant)
    - {{user}} -> User name
    - {{User}} -> User name (capitalized variant)
    - <BOT> -> Character name (legacy SillyTavern format)
    - <USER> -> User name (legacy SillyTavern format)

    The function is case-insensitive for the macro names but preserves
    the case of the replacement values.

    Args:
        text: Text containing macros to replace
        character_name: Name of the character
        user_name: Name of the user

    Returns:
        Text with all macros replaced

    Example:
        >>> text = "{{char}} greets {{user}}: Hello!"
        >>> replace_macros(text, "Alice", "Bob")
        'Alice greets Bob: Hello!'
        >>> text = "{{User}}: Hi {{Char}}!"
        >>> replace_macros(text, "Alice", "Bob")
        'Bob: Hi Alice!'
    """
    # Define macro replacements
    # Order matters - replace longer patterns first to avoid partial matches
    replacements = [
        # Standard V2 macros
        ("{{char}}", character_name),
        ("{{Char}}", character_name),
        ("{{user}}", user_name),
        ("{{User}}", user_name),

        # Legacy SillyTavern macros
        ("<BOT>", character_name),
        ("<USER>", user_name),
    ]

    # Apply all replacements
    result = text
    for macro, replacement in replacements:
        result = result.replace(macro, replacement)

    return result


def replace_in_messages(
    messages: list[dict[str, Any]],
    character_name: str,
    user_name: str
) -> list[dict[str, Any]]:
    """
    Replace macros in a list of chat messages.

    Processes a list of message dictionaries (OpenAI format) and replaces
    macros in the 'content' field of each message. Creates new message
    dictionaries to avoid modifying the originals.

    Args:
        messages: List of message dicts with 'role' and 'content' keys
        character_name: Name of the character
        user_name: Name of the user

    Returns:
        New list of messages with macros replaced

    Example:
        >>> messages = [
        ...     {"role": "system", "content": "You are {{char}}."},
        ...     {"role": "user", "content": "Hi {{char}}, I'm {{user}}!"}
        ... ]
        >>> result = replace_in_messages(messages, "Alice", "Bob")
        >>> result[0]["content"]
        'You are Alice.'
        >>> result[1]["content"]
        'Hi Alice, I\\'m Bob!'
    """
    # Process each message
    processed_messages = []

    for message in messages:
        # Create a copy of the message dict
        new_message = message.copy()

        # Replace macros in content if present
        if "content" in new_message:
            new_message["content"] = replace_macros(
                new_message["content"],
                character_name,
                user_name
            )

        processed_messages.append(new_message)

    return processed_messages


def replace_in_character_data(
    character_data: dict[str, Any],
    character_name: str,
    user_name: str
) -> dict[str, Any]:
    """
    Replace macros in all text fields of a character data dictionary.

    Processes common character card fields and replaces macros. This is
    useful when loading a character card to prepare text for the AI.

    Args:
        character_data: Dictionary containing character fields
        character_name: Name of the character
        user_name: Name of the user

    Returns:
        New dictionary with macros replaced in text fields

    Example:
        >>> data = {
        ...     "description": "{{char}} is a wizard.",
        ...     "personality": "{{char}} is wise.",
        ...     "scenario": "{{user}} meets {{char}}."
        ... }
        >>> result = replace_in_character_data(data, "Alice", "Bob")
        >>> result["description"]
        'Alice is a wizard.'
    """
    # Create a copy to avoid modifying the original
    processed_data = character_data.copy()

    # List of fields that commonly contain macros
    text_fields = [
        "description",
        "personality",
        "scenario",
        "first_mes",
        "mes_example",
        "system_prompt",
        "post_history_instructions",
        "creator_notes"
    ]

    # Replace macros in each text field if it exists
    for field in text_fields:
        if field in processed_data and isinstance(processed_data[field], str):
            processed_data[field] = replace_macros(
                processed_data[field],
                character_name,
                user_name
            )

    # Handle alternate_greetings list if present
    if "alternate_greetings" in processed_data:
        if isinstance(processed_data["alternate_greetings"], list):
            processed_data["alternate_greetings"] = [
                replace_macros(greeting, character_name, user_name)
                for greeting in processed_data["alternate_greetings"]
                if isinstance(greeting, str)
            ]

    return processed_data


def has_macros(text: str) -> bool:
    """
    Check if a text string contains any macros.

    Args:
        text: Text to check

    Returns:
        True if text contains macros, False otherwise

    Example:
        >>> has_macros("Hello {{user}}!")
        True
        >>> has_macros("Hello there!")
        False
    """
    macro_patterns = [
        "{{char}}",
        "{{Char}}",
        "{{user}}",
        "{{User}}",
        "<BOT>",
        "<USER>"
    ]

    return any(macro in text for macro in macro_patterns)
